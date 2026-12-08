extends SceneTree
## The desktop app, started for real in a window and used the way a person would: real mouse
## clicks, double-clicks, a drag and a throw (through x11_input.py, next to this file), the
## right-click menu, a game of hide and seek, fishing, the toys, a hat and a colour variant, several
## mates, the dance party, sizes, characters, a timer and a focus session with their sounds (each
## played by a copy of the app that is started for it, as on a real desktop; on a computer with no
## sound, that copy plays to nobody), mates stepping aside for a full-screen game, Buddy Studio and
## every one of its tabs, and the frame rate dropping while the mates are quiet.
##
## The headless checks (tests/run_tests.gd) cannot open windows; this does. Linux with X11 or
## Xvfb only, as the mouse is driven through X:
## [codeblock]
## xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . -s tests/desktop/desktop_tour.gd -- --fresh
## [/codeblock]
## With SHOT_DIR set, it saves a screenshot of each Buddy Studio tab there, and of a mate with a
## timer, counting and ringing. It quits with 0 when every check passed and 1 otherwise.

const INPUT := "res://tests/desktop/x11_input.py"

var _app: BuddyDesktopApp
var _helper := {}  # the running x11_input.py (see _input)
var _passed := 0
var _failed := 0
var _shots := ""


func _initialize() -> void:
	_shots = OS.get_environment("SHOT_DIR")
	# (Xvfb has no compositor, where the app leaves Godot to draw Studio's and the race's windows on
	# every frame: see DrawWhenChanged.worth_it. The tour checks how they are drawn with one. And
	# their drawing twice a second, whatever happens, is put off, so that the checks show that what
	# they look at never waits for it.)
	DrawWhenChanged.even_without_compositor = true
	DrawWhenChanged.anyway_every = 30.0
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if ok:
		_passed += 1
		print("  ok    " + what)
	else:
		_failed += 1
		print("  FAIL  " + what)


func _wait(seconds: float) -> void:
	await create_timer(seconds).timeout


## Waits until [param condition] is true, for at most [param seconds]. Returns whether it became true.
func _until(condition: Callable, seconds: float) -> bool:
	var end_at := Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < end_at:
		if condition.call():
			return true
		await process_frame
	return bool(condition.call())


## Real mouse input, as a person would make it (see x11_input.py). Returns at once; the input
## arrives over the next frames. One helper keeps running and is sent each command, so it
## happens at once, where it was aimed.
func _input(args: Array) -> void:
	var words := PackedStringArray()
	for a in args:
		words.append(str(a))
	if _helper.is_empty():
		_helper = OS.execute_with_pipe("python3", PackedStringArray([ProjectSettings.globalize_path(INPUT), "serve"]), false)
	var pipe: FileAccess = _helper.get("stdio")
	pipe.store_line(" ".join(words))
	pipe.flush()


## Closes [param menu] once its items have been looked at, and true if it closed. (Not with Escape,
## after the first time: the mates' windows never take the keyboard, so on an X server with no
## window manager a key goes to whatever window is under the pointer, and a menu does not always
## get it. A menu left open would take the next click, meant for something else.)
func _close(menu: MateMenu) -> bool:
	var popup: PopupMenu = menu.get("_popup")
	if popup != null and is_instance_valid(popup):
		popup.hide()
	return await _until(func() -> bool: return not menu.is_open(), 2.0)


## How much of [param window] the screen shows as the window last drew it, from 0 to 1: its
## picture and the screen's pixels, compared on a grid of points (leaving out those under a mate's
## window, which stays on top). 0 while the window's picture is not yet its size, or not drawn.
func _on_screen(window: Window) -> float:
	var drawn := window.get_texture().get_image()
	var screen := DisplayServer.screen_get_image(window.current_screen)
	if drawn == null or screen == null or drawn.get_size() != window.size:
		return 0.0
	# (Not drawn yet, its picture is all clear, and the screen there black: the same colour. Both
	# windows are opaque once drawn.)
	@warning_ignore("integer_division")
	if drawn.get_pixelv(window.size / 2).a < 0.99:
		return 0.0
	var origin := window.position - DisplayServer.screen_get_position(window.current_screen)
	var looked := 0
	var same := 0
	for gy in range(1, 12):
		for gx in range(1, 16):
			@warning_ignore("integer_division")
			var at := Vector2i(window.size.x * gx / 16, window.size.y * gy / 12)
			var on := origin + at
			if not Rect2i(Vector2i.ZERO, screen.get_size()).has_point(on) or _app.stages.any(func(s: MateStage) -> bool:
					return Rect2i(s.window.position, s.window.size).has_point(window.position + at)):
				continue
			looked += 1
			var a := drawn.get_pixelv(at)
			var b := screen.get_pixelv(on)
			if absf(a.r - b.r) < 0.04 and absf(a.g - b.g) < 0.04 and absf(a.b - b.b) < 0.04:
				same += 1
	return float(same) / looked if looked > 0 else 0.0


## Has the mates dance for two seconds (after a second for [param window] to settle), and counts
## the frames drawn meanwhile and those [param window] was drawn in: [code][frames, its][/code].
## (Counted just before each frame is drawn: a window left to Godot is drawn in every one.)
func _drawn_while_dancing(window: Window) -> Array[int]:
	await _wait(1.0)
	var counts: Array[int] = [0, 0]
	var count := func() -> void:
		counts[0] += 1
		if RenderingServer.viewport_get_update_mode(window.get_viewport_rid()) != RenderingServer.VIEWPORT_UPDATE_DISABLED:
			counts[1] += 1
	_app.set_party(true)
	RenderingServer.frame_pre_draw.connect(count)
	await _wait(2.0)
	RenderingServer.frame_pre_draw.disconnect(count)
	_app.set_party(false)
	return counts


## Lets the input helper go.
func _stop_input() -> void:
	if not _helper.is_empty():
		(_helper["stdio"] as FileAccess).store_line("quit")
		(_helper["stdio"] as FileAccess).flush()
		_helper = {}


## True if [param library] has a buddy called [param display_name].
func _has_buddy(library: CharacterLibrary, display_name: String) -> bool:
	return _folder_of(library, display_name) != ""


## Every buddy's folder in [param library].
func _folders(library: CharacterLibrary) -> PackedStringArray:
	var out := PackedStringArray()
	for info in library.available():
		out.append(info.folder)
	return out


## The folder of the buddy called [param display_name] in [param library], or "".
func _folder_of(library: CharacterLibrary, display_name: String) -> String:
	for info in library.available():
		if info.display_name == display_name:
			return info.folder
	return ""


## The frame rate the app should draw at when its busiest mate is this busy (see
## [method MateStage.activity]), as [method BuddyDesktopApp.choose_frame_rate] works it out
## for this computer (on battery, it is lower).
func _frame_rate(busiest: int) -> int:
	var on_battery := _app.settings.battery_saver and DesktopInfo.power_source() == 1
	return BuddyDesktopApp.choose_frame_rate(_app.settings.fps_limit(), false, busiest, on_battery)


## What makes [param stage] count as busy for the frame rate (see [method MateStage.activity]),
## for a check that fails.
func _busy_with(stage: MateStage) -> String:
	return "activity %d, %s, pointer near %s, %d particles, note %s, energy %.2f" % [stage.activity(),
		MateBrain.State.keys()[stage.brain.state], stage.get("_pointer_near"), stage.brain.particles.items.size(),
		stage.view.announcing(), stage.brain.energy]


## Perching ([Perches]) with the real mouse, on a pretend window that DesktopInfo.fake lists: thrown
## onto its title bar, riding along when it moves, getting down and climbing up from the menu,
## falling off when it closes, and the feature switched off and on.
func _perching(stage: MateStage, menu: MateMenu) -> void:
	_check(_app.perches != null, "where the windows can be seen (X11 here), the mates can perch on them")
	if _app.perches == null:
		return
	var brain := stage.brain
	var h := brain.height
	var top := roundi(brain.floor_y - 2.5 * h)
	var listed := func(rect: Rect2i) -> void:
		DesktopInfo.fake = {"windows": [{"id": 7, "rect": rect, "own": false, "maximised": false}]}
	var pretend := func(rect: Rect2i) -> void:
		listed.call(rect)
		_app.perches.refresh_now()
	pretend.call(Rect2i(700, top, 700, roundi(brain.floor_y) - top + 20))
	await _wait(0.3)
	var at := _body_centre(stage)
	_input(["drag", at.x, at.y, 1000, top - roundi(1.2 * h), 0.6])
	_check(await _until(func() -> bool: return brain.state == MateBrain.State.DRAG, 2.0), "the mate is picked up")
	var landed := func() -> bool:
		return brain.perched() and brain.ledge_id() == 7 and absf(brain.foot_y - top) < 1.0 and brain.state != MateBrain.State.FALL
	_check(await _until(landed, 5.0), "let go above a window, it lands on its title bar (feet at %d, title bar at %d)" % [brain.foot_y, top])
	var feet_in_window := Vector2(brain.foot_x, brain.foot_y) - Vector2(stage.window.position)
	_check(Rect2(Vector2.ZERO, Vector2(stage.window.size)).has_point(feet_in_window), "and its window is up there with it")
	# The window moves, a step at a time as if dragged, and Perches sees that for itself, following the
	# window the mate stands on. First the pointer goes, and the Window Seat note and confetti pass, so
	# that nothing else has the app draw every frame.
	_input(["move", 5, 5])
	_check(await _until(func() -> bool: return stage.activity() < 2 and Engine.max_fps == _frame_rate(stage.activity()), 15.0),
		"up there, resting, the app draws %d frames a second (%s)" % [Engine.max_fps, _busy_with(stage)])
	var x_before := brain.foot_x
	for step in range(1, 7):
		var up := roundi(40.0 * step / 6.0)
		listed.call(Rect2i(700 + 10 * step, top - up, 700, roundi(brain.floor_y) - top + 20 + up))
		await _wait(0.1)
	var rode := func() -> bool:
		return brain.perched() and absf(brain.foot_y - (top - 40)) < 1.0 and absf(brain.foot_x - (x_before + 60.0)) < 1.0
	_check(await _until(rode, 2.0), "the window moves, and it rides along (%d, %d)" % [brain.foot_x - x_before, brain.foot_y - top])
	_check(await _until(func() -> bool: return _app.perches.is_moving(7) and Engine.max_fps == _frame_rate(2), 1.0),
		"and while the window moves, the app draws every frame to keep up (%d a second; %s)" % [Engine.max_fps, _busy_with(stage)])

	# Get down, from the menu; then climb up again, from the menu.
	await _wait(0.3)
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 3])
	_check(await _until(func() -> bool: return menu.is_open(), 2.0), "the menu opens up there")
	var popup: PopupMenu = menu.get("_popup")
	var get_down := _find_item(popup, Labels.text("menu.get_down"))
	_check(not get_down.is_empty(), "and offers Get down")
	if not get_down.is_empty():
		_press_item(get_down)
	await _close(menu)
	var on_floor := func() -> bool:
		return not brain.perched() and absf(brain.foot_y - brain.floor_y) < 1.0 and brain.state != MateBrain.State.FALL
	_check(await _until(on_floor, 10.0), "it walks off an end of the title bar and hops down to the floor")
	await _wait(0.3)
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 3])
	_check(await _until(func() -> bool: return menu.is_open(), 2.0), "the menu opens on the floor")
	popup = menu.get("_popup")
	var climb := _find_item(popup, Labels.text("menu.climb"))
	_check(not climb.is_empty(), "and offers Climb onto a window")
	var climbed := [false]
	var watch_climb := func() -> void:
		if brain.state == MateBrain.State.CLIMB:
			climbed[0] = true
	process_frame.connect(watch_climb)
	if not climb.is_empty():
		_press_item(climb)
	await _close(menu)
	_input(["move", 5, 5])
	_check(await _until(func() -> bool: return brain.perched() and brain.ledge_id() == 7, 20.0) and climbed[0],
		"it walks over, climbs up the window's side and stands on its title bar (%d, %d)" % [brain.foot_x, brain.foot_y])
	process_frame.disconnect(watch_climb)

	# The window closes: down it comes. Switched off, there is no looking at the windows at all.
	DesktopInfo.fake = {"windows": []}
	_check(await _until(on_floor, 5.0), "when the window closes, it falls to the floor")
	_app.settings.perching = false
	_app.apply_settings()
	_check(_app.perches == null and brain.ledges == null, "switched off, the windows are not looked at, and there is nothing to perch on")
	_app.settings.perching = true
	_app.apply_settings()
	await process_frame
	_check(_app.perches != null and brain.ledges == _app.perches, "and switched on again, there is")
	DesktopInfo.fake = {}


## A timer and a focus session ([Timers]): Timer > 1 minute chosen in the real menu, its chip counting
## down while the app rests, fast-forwarded to the ring (as the break reminder's section is), the
## menu's answers and a real click that stops it; then a focus session's break call and call back,
## and a click that starts the next stretch; and a timer that goes with its mate into the main
## window when the main window's mate is removed. With SHOT_DIR set, the chip and the ring's note
## are saved as pictures.
func _timers(stage: MateStage, menu: MateMenu) -> void:
	var timers := _app.mate_timers()
	_check(timers != null, "the app has timers")
	if timers == null:
		return
	var brain := stage.brain
	DesktopInfo.fake = {"input": 0.0}  # (somebody is at the computer)
	await _wait(0.3)
	var at := _body_centre(stage)
	_input(["click", at.x, at.y, 3])
	_check(await _until(func() -> bool: return menu.is_open(), 2.0), "the menu opens")
	var popup: PopupMenu = menu.get("_popup")
	var sub := _find_submenu(popup, Labels.text("menu.timer"))
	var one := -1
	if sub != null:
		for i in range(sub.item_count):
			if sub.get_item_text(i) == Labels.text("menu.timer_one_minute"):
				one = i
	_check(one >= 0, "and offers Timer > 1 minute")
	if one >= 0:
		sub.id_pressed.emit(sub.get_item_id(one))
	await _close(menu)
	_input(["move", 5, 5])
	var countdown := timers.of(brain)
	_check(countdown != null and stage.view.timer == countdown and countdown.chip in ["1:00", "0:59"],
		"a 1-minute timer starts, with its chip above the mate (%s)" % (countdown.chip if countdown != null else "none"))
	if countdown == null:
		return
	# The app's own one-second timer counts it down, while the app rests.
	var started := countdown.left
	_check(await _until(func() -> bool: return countdown.left <= started - 2.0, 4.0) and countdown.chip == Timers.clock(countdown.shown_seconds()),
		"the chip counts down by itself, once a second (%s)" % countdown.chip)
	# (Resting: standing about, or asleep if it took a nap meanwhile.)
	var resting := func() -> bool:
		var busy := stage.activity()
		return busy >= 0 and busy <= 1 and Engine.max_fps == _frame_rate(busy)
	_check(await _until(resting, 6.0) and stage.view.shows_timer(),
		"while it only counts, the app rests: %d frames a second (%s)" % [Engine.max_fps, _busy_with(stage)])
	var drawn := stage.redraw_count
	var chips := countdown.serial
	await _wait(3.0)
	_check(countdown.serial - chips <= 4 and stage.activity() <= 1,
		"in 3 seconds the chip changed %d times, and the mate was drawn %d times" % [countdown.serial - chips, stage.redraw_count - drawn])
	if _shots != "":
		await RenderingServer.frame_post_draw
		stage.window.get_texture().get_image().save_png(_shots.path_join("timer_chip.png"))
	# Fast-forward to the end.
	while countdown.left > 6.0:
		timers.tick(5.0)
	_check(not timers.ringing(brain), "five seconds before the end, it has not rung yet (%s)" % countdown.chip)
	for _i in range(2):
		timers.tick(5.0)
	_check(timers.ringing(brain) and stage.ringing() and stage.view.announcing(), "when the time is up, the mate rings, with a note above it")
	var sounds := _app.sounds
	var copy := int(sounds.get("_helper")) if sounds != null else -1
	_check(Sounds.heard() and sounds != null and sounds.last.get("choice") == "alarm" and sounds.last.get("kind") == "timer" and copy > 0
		and OS.is_process_running(copy) and sounds.playing(),
		"and its alarm plays, in a copy of the app started for that one sound (%s)" % [sounds.last.get("path") if sounds != null else ""])
	menu.open()
	popup = menu.get("_popup")
	_check(popup.get_item_text(0) == Labels.text("menu.timer_stop")
		and popup.get_item_text(1) == Labels.text("menu.timer_snooze", {"minutes": Timers.ADD_MINUTES}),
		"its menu starts with Stop the timer and Ring again in 5 minutes")
	popup.hide()
	if _shots != "":
		await _wait(1.0)
		await RenderingServer.frame_post_draw
		stage.window.get_texture().get_image().save_png(_shots.path_join("timer_ring.png"))
	await _wait(0.3)
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 1])
	_check(await _until(func() -> bool: return timers.of(brain) == null and not stage.reminding(), 2.0) and stage.view.timer == null,
		"a click on the mate stops it")
	_check(sounds != null and not sounds.playing() and await _until(func() -> bool: return copy <= 0 or not OS.is_process_running(copy), 3.0),
		"and its sound: the copy that played it is gone")
	# A sound left to play ends by itself, and the copy with it; the main app keeps no audio open.
	var sound_began := Time.get_ticks_msec()
	var tried := _app.sound_player().try_out("chime") > 0
	copy = int(_app.sound_player().get("_helper"))
	var began := copy > 0 and OS.is_process_running(copy)
	var ended := await _until(func() -> bool: return not _app.sound_player().playing(), 20.0)
	_check(tried and began and ended and AudioServer.get_driver_name() == "Dummy",
		"a sound that is not stopped ends by itself, and the copy that played it quits (%.1f s); the app itself keeps the Dummy audio driver"
			% ((Time.get_ticks_msec() - sound_began) / 1000.0))

	# One of the user's own, from a folder they chose: the copy is started with that file's own path.
	var chosen := OS.get_user_data_dir().path_join("_tour sounds")
	DirAccess.make_dir_recursive_absolute(chosen)
	var bell := FileAccess.open(chosen.path_join("Tour bell.wav"), FileAccess.WRITE)
	bell.store_buffer(FileAccess.get_file_as_bytes("res://sounds/chime.wav"))
	bell.close()
	_app.settings.sounds_folder = chosen
	_app.settings.save()
	sound_began = Time.get_ticks_msec()
	tried = _app.sound_player().try_out("file:Tour bell.wav") > 0
	copy = int(_app.sound_player().get("_helper"))
	began = copy > 0 and OS.is_process_running(copy)
	var own_path := str(_app.sound_player().last.get("path"))
	ended = await _until(func() -> bool: return not _app.sound_player().playing(), 20.0)
	_check(Sounds.chosen == chosen and Sounds.own_files() == PackedStringArray(["Tour bell.wav"]) and tried and began and ended
		and own_path == chosen.path_join("Tour bell.wav"),
		"with a folder of the user's own sounds chosen, a sound in it is played by a copy of the app too (%.1f s): %s"
			% [(Time.get_ticks_msec() - sound_began) / 1000.0, own_path.get_file()])
	_app.settings.sounds_folder = ""
	_app.settings.save()
	DirAccess.remove_absolute(chosen.path_join("Tour bell.wav"))
	DirAccess.remove_absolute(chosen)
	_check(Sounds.chosen == "" and Sounds.folder_in_use() == Sounds.folder and _app.sound_player().resolve("file:Tour bell.wav") == "chime",
		"and back in the usual folder, what was set to play it plays the usual sound")

	# A focus session, fast-forwarded: the break call, then the call back, and a click to go on.
	await _wait(0.5)
	var focus := timers.start_focus(brain)
	for _i in range(roundi(_app.settings.focus_minutes * 60.0 / 5.0)):
		timers.tick(5.0)
	_check(focus.phase == Timers.Phase.BREAK and stage.ringing() and stage.view.timer == focus,
		"a focus session: after its stretch of focus the mate calls a break")
	for _i in range(roundi(_app.settings.focus_break_minutes * 60.0 / 5.0)):
		timers.tick(5.0)
	menu.open()
	popup = menu.get("_popup")
	_check(focus.phase == Timers.Phase.READY and stage.ringing() and popup.get_item_text(0) == Labels.text("menu.timer_focus_next"),
		"after the break it calls you back, and its menu starts with Start the next focus session")
	popup.hide()
	await _wait(0.3)
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 1])
	_check(await _until(func() -> bool: return focus.phase == Timers.Phase.FOCUS, 2.0), "a click on the mate starts the next stretch of focus")
	timers.stop(brain)

	# The main window's mate removed: the last mate takes its place there, timer and all.
	_app.add_mate("kori")
	_check(await _until(func() -> bool: return _app.stages.size() == 2 and _app.stages[1].brain.state != MateBrain.State.FALL, 5.0),
		"another mate arrives")
	var last := _app.stages[1]
	var kept := timers.start(last.brain, 10)
	var last_brain := last.brain
	_app.remove_mate(stage)
	await _wait(0.3)
	_check(_app.stages.size() == 1 and _app.stages[0] == stage and stage.brain == last_brain and stage.view.timer == kept
		and timers.of(stage.brain) == kept and stage.view.shows_timer(),
		"removing the main window's mate, the other takes its place there with its timer's chip")
	timers.stop_all()
	DesktopInfo.fake = {}
	_input(["move", 5, 5])


## A pretend full-screen game in front over [param area] (none for an empty one), with somebody at the
## computer. The app is told at once, as its watch would tell it within a second.
func _game_in_front(area: Rect2i) -> void:
	var front := {"ok": true, "fullscreen": area.has_area()}
	if area.has_area():
		front["screen_rect"] = area
	DesktopInfo.fake = {"foreground": front, "input": 0.0}
	_app.fullscreen.check()


## No game, and two mates standing on the floor: [param first] [param across] the screen from its left
## side (0 to 1), and [param second] as far from its right side. Returns once their windows have
## followed them.
func _stand_apart(first: MateStage, second: MateStage, across: float) -> void:
	_game_in_front(Rect2i())
	var area := DisplayServer.screen_get_usable_rect(DisplayServer.get_primary_screen())
	for each: Array in [[first, across], [second, 1.0 - across]]:
		var brain: MateBrain = (each[0] as MateStage).brain
		brain.stop_dance()
		brain.place(area.position.x + area.size.x * float(each[1]), brain.floor_y)
		brain.wake()
	await _wait(0.3)


## Stepping aside for a full-screen game (a pretend one: DesktopInfo.fake) in the app's main window,
## which Godot cannot hide: here, with no window manager to minimise it, it is moved off the screen.
## The app must go by where each mate would be shown, not by where its window is meanwhile: when a
## stretch of focus ends on another mate (the settings are saved and passed on), when the mates are
## called back, and when the main window's mate is removed, each while that mate is aside. Each case
## starts with no game, and a mate on each half of the screen.
func _aside_for_games(stage: MateStage) -> void:
	_check(_app.fullscreen != null, "where the window in front can be asked about (X11 here), the app looks out for full-screen games")
	if _app.fullscreen == null:
		return
	var acting := _app.settings.auto_actions
	_app.settings.auto_actions = false  # (a mate that skates off of its own would leave its half of the screen)
	_app.add_mate("ember")
	_check(await _until(func() -> bool: return _app.stages.size() == 2 and _app.stages[1].brain.state != MateBrain.State.FALL, 5.0),
		"another mate arrives")
	var other: MateStage = _app.stages[1]
	var primary := DisplayServer.get_primary_screen()
	var screen := Rect2i(DisplayServer.screen_get_position(primary), DisplayServer.screen_get_size(primary))
	@warning_ignore("integer_division")
	var left := Rect2i(screen.position, Vector2i(screen.size.x / 2, screen.size.y))
	var right := Rect2i(left.end.x, screen.position.y, screen.end.x - left.end.x, screen.size.y)
	var window_of := func(each: MateStage) -> Rect2i: return Rect2i(each.window.position, each.window.size)
	var off_screen := func(each: MateStage) -> bool: return not screen.intersects(window_of.call(each))

	# A stretch of focus ends on the other mate: the settings are saved and passed on, and the app asks
	# again which mates are in the game's way. The main window's mate, its window off the screen, must
	# not be taken for clear of the game then.
	await _stand_apart(stage, other, 0.2)
	var was: Rect2i = window_of.call(stage)
	_game_in_front(left)
	_check(stage.paused and off_screen.call(stage) and not other.paused,
		"a full-screen game on the left half: the main window's mate steps aside, its window moved off the screen (%s)" % window_of.call(stage))
	var timers := _app.mate_timers()
	var stretch := timers.start_focus(other.brain)
	stretch.left = 1.0
	timers.tick(2.0)
	_check(stretch.phase == Timers.Phase.BREAK and stage.paused and not stage.view.visible and off_screen.call(stage),
		"a stretch of focus ends on the mate on the right half: the main window's mate stays aside, its window off the screen (%s)"
		% window_of.call(stage))
	timers.stop(other.brain)
	_game_in_front(Rect2i())
	_check(not stage.paused and stage.view.visible and window_of.call(stage) == was,
		"once the game has gone it is back exactly where it was: %s (was %s)" % [window_of.call(stage), was])

	# The mates called back (the first item of the menu the tray icon opens) while the main window's mate
	# is aside for a game on the right half. Dropped in a third of the way across, clear of the game, it
	# comes back at once; the other, dropped in two thirds of the way across, into the game's way,
	# steps aside at once. The app goes by where they are now.
	await _stand_apart(stage, other, 0.8)
	_game_in_front(right)
	var aside: bool = stage.paused and off_screen.call(stage) and not other.paused
	_app.call_mates_back()
	_check(aside and not stage.paused and stage.view.visible and screen.encloses(window_of.call(stage))
		and not right.intersects(window_of.call(stage)),
		"called back while aside for a game, the main window's mate is dropped in clear of it, and comes back at once (%s; aside %s, shown %s)"
		% [window_of.call(stage), stage.paused, stage.view.visible])
	_check(other.paused and not other.window.visible,
		"and the other mate, dropped into the game's way, steps aside at once (paused %s, its window shown %s)" % [other.paused, other.window.visible])
	# Aside for a game on the left half, and called back into the game's way (dropped in a third of the
	# way across, further along than it stood): it stays aside, and its window stays off the screen. (It
	# once came onto the screen there, showing nothing and taking clicks.)
	await _stand_apart(stage, other, 0.2)
	_game_in_front(left)
	aside = stage.paused and off_screen.call(stage) and not other.paused
	var stood := stage.brain.foot_x
	_app.call_mates_back()
	_check(aside and stage.paused and off_screen.call(stage) and absf(stage.brain.foot_x - stood) > 100.0
		and left.intersects(stage.screen_rect()) and not other.paused,
		"called back into the game's way, it stays aside, and its window stays off the screen (%s; dropped in at %d, it stood at %d)"
		% [window_of.call(stage), stage.brain.foot_x, stood])

	# The main window's mate removed while it is aside ("Remove this mate", in the menu the tray icon
	# opens, which is that mate's): the other mate moves into the main window where it is, and clear of
	# the game it can be seen.
	await _stand_apart(stage, other, 0.2)
	_game_in_front(left)
	aside = stage.paused and off_screen.call(stage) and not other.paused
	var mover := other.brain
	var there: Rect2i = window_of.call(other)
	_app.remove_mate(stage)
	_check(aside and _app.stages.size() == 1 and _app.stages[0] == stage and stage.brain == mover and not stage.paused
		and stage.view.visible and window_of.call(stage) == there,
		"the main window's mate removed while it is aside: the other mate moves in, clear of the game, and can be seen where it was (%s, was %s; aside %s, shown %s)"
		% [window_of.call(stage), there, stage.paused, stage.view.visible])
	_game_in_front(Rect2i())
	DesktopInfo.fake = {}
	_app.settings.auto_actions = acting


## Picks [param item] in the submenu called [param submenu] of the open [param menu], as a click on
## it would; true if there was such an item.
func _choose(menu: MateMenu, submenu: String, item: String) -> bool:
	var sub := _find_submenu(menu.get("_popup"), submenu)
	if sub != null:
		for k in range(sub.item_count):
			if sub.get_item_text(k) == item:
				sub.id_pressed.emit(sub.get_item_id(k))
				return true
	return false


## True if [param item] is ticked in the submenu called [param submenu] of the open [param menu].
func _ticked(menu: MateMenu, submenu: String, item: String) -> bool:
	var sub := _find_submenu(menu.get("_popup"), submenu)
	if sub != null:
		for k in range(sub.item_count):
			if sub.get_item_text(k) == item:
				return sub.is_item_checked(k)
	return false


## Every item of [param popup] and of its submenus, all the way down: the menu is grouped into
## submenus, and what is looked for may be in any of them.
func _menu_items(popup: PopupMenu) -> PackedStringArray:
	var texts := PackedStringArray()
	for i in range(popup.item_count):
		texts.append(popup.get_item_text(i))
		var sub := popup.get_item_submenu_node(i)
		if sub != null:
			texts.append_array(_menu_items(sub))
	return texts


## The submenu called [param name] in [param popup] or in one of its submenus, or null.
func _find_submenu(popup: PopupMenu, name: String) -> PopupMenu:
	for i in range(popup.item_count):
		var sub := popup.get_item_submenu_node(i)
		if sub == null:
			continue
		if popup.get_item_text(i) == name:
			return sub
		var deeper := _find_submenu(sub, name)
		if deeper != null:
			return deeper
	return null


## Where the item [param text] (not a submenu) is in [param popup] or its submenus: [the menu it is
## in, its index there], or [] when it is nowhere.
func _find_item(popup: PopupMenu, text: String) -> Array:
	for i in range(popup.item_count):
		var sub := popup.get_item_submenu_node(i)
		if sub == null and popup.get_item_text(i) == text:
			return [popup, i]
		if sub != null:
			var found := _find_item(sub, text)
			if not found.is_empty():
				return found
	return []


## Picks the item [param found] (from [method _find_item]), as a click on it would.
func _press_item(found: Array) -> void:
	var owner: PopupMenu = found[0]
	owner.id_pressed.emit(owner.get_item_id(found[1]))


## The last frame drawn in [param stage]'s window, and where its hat sits on its head in it: the
## middle of the top of the head, in the window's pixels, and how wide the hat is, in pixels.
func _picture_and_hat(stage: MateStage) -> Array:
	await RenderingServer.frame_post_draw
	var image := stage.window.get_texture().get_image()
	image.convert(Image.FORMAT_RGBA8)
	var view := stage.view
	var h := view.character_height
	var spot := stage.character.hat_spot(view.current_frame())
	var xform := MateRenderer.character_transform(stage.character, h, view.feet_in_window(), stage.brain.body, stage.brain.facing)
	return [image, xform * (Vector2(spot.x, spot.y) * h), spot.z * h]


## How many of the pixels of [param image] in [param box] are drawn (more than faintly), and how
## many of those [param kind] says yes to.
func _pixels(image: Image, box: Rect2i, kind: Callable) -> Vector2i:
	var drawn := 0
	var matching := 0
	box = box.intersection(Rect2i(Vector2i.ZERO, image.get_size()))
	for y in range(box.position.y, box.end.y):
		for x in range(box.position.x, box.end.x):
			var c := image.get_pixel(x, y)
			if c.a > 0.5:
				drawn += 1
				matching += 1 if kind.call(c) else 0
	return Vector2i(drawn, matching)


## A hat and a colour variant, chosen from the menu: the hat is drawn on the mate's head, in a
## window grown to fit it, and the mate in the colours chosen, while the hat keeps its own; and the
## app rests as ever.
func _hats_and_colours(stage: MateStage, menu: MateMenu, resting: int) -> void:
	await _wait(0.3)
	var at := _body_centre(stage)
	_input(["click", at.x, at.y, 3])
	_check(await _until(func() -> bool: return menu.is_open(), 2.0), "the menu opens")
	var popup: PopupMenu = menu.get("_popup")
	var items := PackedStringArray()
	items.append_array(_menu_items(popup))
	_check(Labels.text("menu.hat") in items and Labels.text("menu.colour") in items, "and offers Hat and Colour")
	var tall := stage.window.size.y
	_check(_choose(menu, Labels.text("menu.hat"), Labels.text("hat.party")), "Hat > Party hat")
	await _close(menu)
	_input(["move", 5, 5])
	_check(stage.settings.hat == "party" and await _until(func() -> bool: return stage.window.size.y > tall, 1.0),
		"puts a party hat on the mate, and its window grows to fit it (%d to %d pixels tall)" % [tall, stage.window.size.y])
	# The cone of the hat, just above the head: pink, in the last frame drawn.
	var seen: Array = await _picture_and_hat(stage)
	var top: Vector2 = seen[1]
	var w: float = seen[2]
	var cone := Rect2i(Vector2i(roundi(top.x - 0.08 * w), roundi(top.y - 0.6 * w)), Vector2i(roundi(0.16 * w), roundi(0.4 * w)))
	var pink := _pixels(seen[0], cone, func(c: Color) -> bool: return c.r > 0.75 and c.b > 0.45 and c.g < 0.65)
	_check(pink.x >= cone.get_area() * 0.8 and pink.y >= pink.x * 0.6,
		"and it is there, on its head: %d of the %d pixels just above it are the hat's pink" % [pink.y, pink.x])
	_check(await _until(func() -> bool: return stage.activity() == 1 and Engine.max_fps == resting, 10.0),
		"wearing a hat, standing quietly, the app rests as ever (%d frames a second; %s)" % [Engine.max_fps, _busy_with(stage)])

	# A colour, and a crown: the mate in mint, the crown in its own gold.
	await _wait(0.3)
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 3])
	_check(await _until(func() -> bool: return menu.is_open(), 2.0) and _ticked(menu, Labels.text("menu.hat"), Labels.text("hat.party")),
		"the menu ticks the hat it wears")
	seen = await _picture_and_hat(stage)
	var feet := stage.view.feet_in_window()
	var h := stage.view.character_height
	var body := Rect2i(Vector2i(roundi(feet.x - 0.2 * h), roundi(feet.y - 0.8 * h)), Vector2i(roundi(0.4 * h), roundi(0.2 * h)))
	# (Blue: more blue than green, as well as than red. Mint has more blue than red too.)
	var blue := _pixels(seen[0], body, func(c: Color) -> bool: return c.b > c.r + 0.05 and c.b > c.g + 0.02)
	_check(_choose(menu, Labels.text("menu.colour"), Labels.text("colour.mint")), "Colour > Mint")
	await _close(menu)
	_input(["move", 5, 5])
	stage.set_hat("crown")
	_check(stage.settings.colour == "mint" and stage.view.has_layers(), "shows the mate in mint, its picture drawn through the variant's shader")
	seen = await _picture_and_hat(stage)
	feet = stage.view.feet_in_window()
	body = Rect2i(Vector2i(roundi(feet.x - 0.2 * h), roundi(feet.y - 0.8 * h)), Vector2i(roundi(0.4 * h), roundi(0.2 * h)))
	var green := _pixels(seen[0], body, func(c: Color) -> bool: return c.g > c.r + 0.03 and c.g > c.b)
	var still_blue := _pixels(seen[0], body, func(c: Color) -> bool: return c.b > c.r + 0.05 and c.b > c.g + 0.02)
	top = seen[1]
	w = seen[2]
	var band := Rect2i(Vector2i(roundi(top.x - 0.3 * w), roundi(top.y - 0.2 * w)), Vector2i(roundi(0.6 * w), roundi(0.12 * w)))
	var gold := _pixels(seen[0], band, func(c: Color) -> bool: return c.r > c.b + 0.2 and c.g > c.b + 0.1)
	_check(blue.x > 0 and blue.y >= blue.x * 0.6 and green.x > 0 and green.y >= green.x * 0.4 and still_blue.y < blue.y / 2,
		"Kori, pale blue (%d of %d pixels), is mint green now (%d of %d; %d still blue)" % [blue.y, blue.x, green.y, green.x, still_blue.y])
	_check(gold.x > 0 and gold.y >= gold.x * 0.5, "and her crown keeps its gold (%d of %d pixels)" % [gold.y, gold.x])
	_check(await _until(func() -> bool: return stage.activity() == 1 and Engine.max_fps == resting, 10.0),
		"with a hat and in a colour, standing quietly, the app rests as ever (%d frames a second; %s)" % [Engine.max_fps, _busy_with(stage)])

	# Off again: the window as it was, nothing above the head, its own colours.
	stage.set_hat("")
	stage.set_colour("")
	_check(await _until(func() -> bool: return stage.window.size.y == tall, 1.0) and not stage.view.has_layers(),
		"No hat and Its own colours: the window is as it was, and the shader's layers go")
	seen = await _picture_and_hat(stage)
	top = seen[1]
	var empty := _pixels(seen[0], Rect2i(Vector2i(roundi(top.x - 0.08 * w), roundi(top.y - 0.6 * w)), Vector2i(roundi(0.16 * w), roundi(0.4 * w))),
		func(_c: Color) -> bool: return true)
	_check(empty.x == 0, "and nothing is drawn above its head (%d pixels)" % empty.x)


## The middle of a mate's body, in screen pixels.
func _body_centre(stage: MateStage) -> Vector2:
	var rect := stage._body_rect()
	return Vector2(stage.window.position) + rect.get_center()


func _run() -> void:
	print("Desktop tour (the app in a real window, driven by real mouse input)")
	root.add_child(load("res://main.tscn").instantiate())
	_app = root.get_child(root.get_child_count() - 1) as BuddyDesktopApp
	_check(await _until(func() -> bool: return not _app.stages.is_empty(), 5.0), "the app starts with a mate")
	var stage: MateStage = _app.stages[0]
	# A quiet desktop: the mate stays put unless told otherwise.
	_app.settings.wander = false
	_app.settings.auto_dance = false

	# ---- It arrives and stands on the floor ----
	_check(await _until(func() -> bool: return stage.brain.state != MateBrain.State.FALL, 5.0), "it drops in and lands")
	_check(stage.character.id == "panda", "a fresh start begins with Panda, the buddy a new mate starts as (%s)" % stage.character.id)
	var area := DisplayServer.screen_get_usable_rect(DisplayServer.get_primary_screen())
	_check(absf(stage.brain.foot_y - stage.brain.floor_y) < 1.0 and stage.brain.floor_y <= area.end.y,
		"it stands on the bottom of the screen (feet at %d, floor %d)" % [stage.brain.foot_y, stage.brain.floor_y])
	var feet_in_window := Vector2(stage.brain.foot_x, stage.brain.foot_y) - Vector2(stage.window.position)
	_check(Rect2(Vector2.ZERO, Vector2(stage.window.size)).has_point(feet_in_window), "its window is where its feet are")
	_check(not stage.window.mouse_passthrough_polygon.is_empty(), "clicks go through the empty part of its window")
	_input(["move", area.position.x + 5, area.position.y + 5])  # (the pointer away from the mate)
	var resting := _frame_rate(1)
	# (Up to 10 s: a note or sparkles from landing keep it busy for a few seconds first.)
	_check(await _until(func() -> bool: return stage.activity() == 1 and Engine.max_fps == resting, 10.0),
		"standing quietly, the app draws %d frames a second (now %d; %s)" % [resting, Engine.max_fps, _busy_with(stage)])

	# ---- A click: a happy hop ----
	var at := _body_centre(stage)
	_input(["click", at.x, at.y])
	_check(await _until(func() -> bool: return stage.brain.get("_poke_t") < 0.9, 2.0), "a click makes it hop")
	var moving := _frame_rate(2)
	_check(await _until(func() -> bool: return Engine.max_fps == moving, 1.0),
		"and with the pointer on it, the frame rate goes back up to %d (now %d)" % [moving, Engine.max_fps])

	# ---- A double-click: it dances, and again: it stops ----
	await _until(func() -> bool: return stage.brain.get("_poke_t") >= 0.9, 2.0)
	at = _body_centre(stage)
	_input(["double", at.x, at.y])
	_check(await _until(func() -> bool: return stage.brain.is_dancing(), 2.0), "a double-click starts a dance")
	await _wait(0.8)  # (longer than a double-click takes, so the next click starts a new one)
	at = _body_centre(stage)
	_input(["double", at.x, at.y])
	_check(await _until(func() -> bool: return not stage.brain.is_dancing(), 2.0), "and another stops it")

	# ---- A drag and a throw ----
	await _wait(0.6)
	at = _body_centre(stage)
	var start_x := stage.brain.foot_x
	_input(["drag", at.x, at.y, at.x + 260, at.y - 220, 0.7])
	_check(await _until(func() -> bool: return stage.brain.state == MateBrain.State.DRAG, 2.0), "it can be picked up")
	_check(await _until(func() -> bool: return stage.brain.state == MateBrain.State.FALL, 3.0), "let go in mid-air, it falls")
	_check(await _until(func() -> bool: return stage.brain.state != MateBrain.State.FALL, 4.0) and stage.brain.foot_x > start_x + 100,
		"and lands where it was carried (moved %d pixels)" % (stage.brain.foot_x - start_x))

	# ---- Petting: stroking it to and fro with the pointer, no button held, and the wheel ----
	await _wait(0.5)
	at = _body_centre(stage)
	_input(["stroke", at.x, at.y, roundi(stage.brain.height * 0.5), 8, 1.4])
	_check(await _until(func() -> bool: return stage.brain.state == MateBrain.State.PET, 3.0),
		"stroking it to and fro with the pointer pets it")
	_check(await _until(func() -> bool: return stage.brain.state == MateBrain.State.IDLE, 6.0),
		"and a moment after the last stroke, it stands about again")
	at = _body_centre(stage)
	_input(["wheel", at.x, at.y, 5])
	_check(await _until(func() -> bool: return stage.brain.state == MateBrain.State.PET, 3.0), "rolling the wheel over it pets it too")
	await _until(func() -> bool: return stage.brain.state == MateBrain.State.IDLE, 6.0)

	# ---- A middle-click: a treat ----
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 2])
	_check(await _until(func() -> bool: return stage.brain.state == MateBrain.State.EAT, 2.0), "a middle-click gives it a treat")
	_check(await _until(func() -> bool: return stage.brain.state == MateBrain.State.IDLE, 5.0) and stage.brain.particles.items.all(
		func(p: Particle) -> bool: return p.kind != Particle.Kind.TREAT), "which it eats up")

	# ---- The right-click menu (Kori's, whose dances and action the checks below ask for by name) ----
	await _wait(0.5)
	stage.set_character("kori")
	_check(await _until(func() -> bool: return stage.character.id == "kori" and stage.brain.state != MateBrain.State.FALL, 5.0),
		"it can become Kori")
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 3])
	var menu: MateMenu = stage.get("_menu")
	_check(await _until(func() -> bool: return menu.is_open(), 2.0), "a right-click opens the menu")
	var popup: PopupMenu = menu.get("_popup")
	var items := PackedStringArray()
	items.append_array(_menu_items(popup))
	for wanted in ["menu.dance", "menu.actions", "menu.break_reminder", "menu.settings", "menu.help", "menu.quit"]:
		_check(Labels.text(wanted) in items, "the menu has %s" % Labels.text(wanted))
	var popup_id := popup.get_instance_id()
	_input(["key", "Escape"])
	_check(await _until(func() -> bool: return not menu.is_open(), 2.0), "Escape closes it")
	_check(await _until(func() -> bool: return menu.get("_popup") == null and not is_instance_id_valid(popup_id), 2.0),
		"and a closed menu is freed, to be built afresh next time")

	# ---- An action that goes somewhere: Kori's Skate Off ----
	var skate_from := stage.brain.foot_x
	var window_from := stage.window.position.x
	_check(stage.character.id == "kori" and stage.brain.do_action("action_skate_off"), "Kori skates off when asked")
	# (Its pictures are read first, in the background, which can take a few seconds on a slow machine.)
	var skating_since := Time.get_ticks_msec()
	_check(await _until(func() -> bool: return absf(stage.brain.foot_x - skate_from) > stage.brain.height, 14.0)
		and stage.window.position.x != window_from, "and its window goes with it across the screen (%.1f s, from %d to %d)" % [
			(Time.get_ticks_msec() - skating_since) / 1000.0, skate_from, stage.brain.foot_x])
	_check(await _until(func() -> bool: return not stage.brain.is_acting(), 8.0), "then it is done")

	# ---- Hide and seek, clicked with the real mouse ----
	await _wait(0.5)
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 3])
	_check(await _until(func() -> bool: return menu.is_open(), 2.0), "the menu opens again")
	popup = menu.get("_popup")  # (made afresh each time it opens)
	items.clear()
	items.append_array(_menu_items(popup))
	_check(Labels.text("menu.seek_play") in items, "and offers Play hide and seek")
	_check(await _close(menu), "and it closes")
	_check(_app.start_hide_and_seek(stage), "a game of hide and seek starts")
	var game := _app.hide_and_seek
	var bush_windows: Array[Window] = []
	for child in _app.get_node("HideAndSeek").get_children():
		if child is Window:
			bush_windows.append(child)
	_check(bush_windows.size() == game.bushes.size() + 1 and game.bushes.size() >= HideAndSeek.FEWEST,
		"%d bushes spring up, each in a window of its own, and the prompt in one more" % game.bushes.size())
	_check(not bush_windows[0].mouse_passthrough_polygon.is_empty(), "a click beside a bush goes through its window")
	_check(await _until(func() -> bool: return game.phase == HideAndSeek.Phase.SEEKING, 40.0) and stage.brain.hidden,
		"it hides behind a bush, sneaks about, and the player is asked to find it")
	var wrong := (game.hidden_in + 1) % game.bushes.size()
	var spot := game.bushes[wrong].rect(game.floor_y)
	_input(["click", spot.get_center().x, spot.end.y - spot.size.y * 0.35])
	_check(await _until(func() -> bool: return game.tries == 1, 2.0) and stage.brain.hidden and game.prompt_key == "seek.not_here",
		"a click on the wrong bush rustles it, and it is not there")
	spot = game.bushes[game.hidden_in].rect(game.floor_y)
	await _wait(0.5)
	_input(["click", spot.get_center().x, spot.end.y - spot.size.y * 0.35])
	_check(await _until(func() -> bool: return game.phase == HideAndSeek.Phase.FOUND, 2.0) and not stage.brain.hidden,
		"a click on the right bush finds it, and it pops out")
	_check(await _until(func() -> bool: return stage.brain.hidden, 30.0), "a moment later it hides again")
	spot = game.bushes[0].rect(game.floor_y)
	_input(["click", spot.get_center().x, spot.end.y - spot.size.y * 0.35, 3])
	_check(await _until(func() -> bool: return menu.is_open(), 2.0), "a right-click on a bush opens the hiding mate's menu")
	popup = menu.get("_popup")
	items.clear()
	items.append_array(_menu_items(popup))
	_check(Labels.text("menu.seek_stop") in items and not Labels.text("menu.dance") in items,
		"with Stop hide and seek in it, and nothing that would give it away")
	_check(await _close(menu), "and it closes")
	_app.stop_hide_and_seek()
	await process_frame
	await process_frame
	_check(not _app.has_node("HideAndSeek") and not stage.brain.hidden and not stage.brain.playing,
		"stopped, the bushes go and the mate comes out")
	# (Let go of here too, as the game holds the mate's brain: see the check that the brains of mates
	# taken away are freed.)
	var game_ref: WeakRef = weakref(game)
	game = null
	_check(await _until(func() -> bool: return game_ref.get_ref() == null, 2.0), "and the game is freed")
	# (The pointer away: it was last on a bush, and if the mate was hiding there it comes out right
	# under it, and a pointer near a mate rightly keeps the full frame rate.)
	_input(["move", area.position.x + 5, area.position.y + 5])
	_check(await _until(func() -> bool: return stage.activity() <= 1 and Engine.max_fps == resting, 10.0),
		"and the app draws %d frames a second again (now %d; %s)" % [resting, Engine.max_fps, _busy_with(stage)])

	# ---- Fishing ----
	await _wait(0.5)
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 3])
	_check(await _until(func() -> bool: return menu.is_open(), 2.0), "the menu opens")
	popup = menu.get("_popup")
	items.clear()
	items.append_array(_menu_items(popup))
	_check(Labels.text("menu.fish") in items, "and offers Go fishing")
	_check(await _close(menu), "and it closes")
	_check(_app.start_fishing(stage), "the mate goes fishing")
	var fishing: Fishing = _app.fishing_of(stage)
	_check(await _until(func() -> bool: return fishing.phase == Fishing.Phase.WAITING, 6.0) and fishing.cast_out,
		"a pond appears beside it, and it casts")
	var pond_windows: Array[Window] = []
	for child in _app.get_node("Fishing").get_children():
		if child is Window:
			pond_windows.append(child)
	_check(pond_windows.size() == 1 and not Rect2i(pond_windows[0].position, pond_windows[0].size).intersects(stage.screen_rect())
		and pond_windows[0].mouse_passthrough, "the pond has a window of its own beside the mate's, which every click goes through")
	_input(["move", 5, 5])  # (away from the mate: while the pointer is near one, the app draws every frame)
	_check(await _until(func() -> bool: return stage.activity() <= 1 and Engine.max_fps == resting, 6.0)
		and fishing.phase == Fishing.Phase.WAITING, "while it waits for a bite, the app draws %d frames a second" % resting)
	fishing.set("_wait", 0.0)  # (and then something bites at once, rather than in up to a minute)
	_check(await _until(func() -> bool: return not _app.catches.is_empty(), 30.0), "something bites, and it lands its catch on the bank")
	var caught: FishingCatch = _app.catches[0]
	var what := "coin" if caught.kind == FishingCatch.Kind.COIN else "boot"
	var catch_windows: Dictionary = _app.get_node("Fishing").get("_catches")
	var shown_alone := func() -> bool: return catch_windows.has(caught) and (catch_windows[caught] as Window).visible
	_check(await _until(shown_alone, 3.0), "the %s lands on the bank, in a window of its own" % what)
	_check(await _until(func() -> bool: return fishing.carrying == caught, 20.0) and fishing.rod_down(),
		"the mate puts its rod down, goes to get the %s and picks it up" % what)
	_check(await _until(func() -> bool: return caught.carried and not shown_alone.call(), 2.0),
		"in the mate's hands the %s's own window hides" % what)
	# The mate's window draws it instead, where it is: look at the pixels there, in the last frame
	# drawn. (Kori is pale blue, outlined in dark blue; a boot is brown, and a coin grey and gold.)
	await RenderingServer.frame_post_draw
	var drawn_there := stage.view.drawn_catch == caught
	var in_window := stage.window.get_texture().get_image()
	in_window.convert(Image.FORMAT_RGBA8)
	var half := caught.reach() * 0.6
	var box := Rect2i(Vector2i((caught.pos - Vector2(half, half)).round()) - stage.window.position, Vector2i(Vector2(2.0 * half, 2.0 * half).round()))
	box = box.intersection(Rect2i(Vector2i.ZERO, in_window.get_size()))
	var opaque := 0
	var not_blue := 0
	for y in range(box.position.y, box.end.y):
		for x in range(box.position.x, box.end.x):
			var c := in_window.get_pixel(x, y)
			if c.a > 0.5:
				opaque += 1
				not_blue += 1 if c.b <= c.r + 0.05 else 0
	_check(drawn_there and opaque >= box.get_area() / 4 and not_blue >= 0.6 * opaque,
		"and the mate's window draws it there, in its hands (%d of the %d pixels drawn there are the %s's)" % [not_blue, opaque, what])
	_check(await _until(func() -> bool: return caught.gone() and not _app.catches.has(caught), 6.0), "then the %s vanishes" % what)
	var fishing_spot: Vector2 = fishing.get("_stood")
	_check(await _until(func() -> bool: return fishing.phase == Fishing.Phase.WAITING and fishing.cast_out, 15.0)
		and absf(stage.brain.foot_x - fishing_spot.x) <= 0.05 * stage.brain.height and stage.brain.facing == fishing.side,
		"and the mate goes back to its spot, faces the pond and casts again")
	# Stopped while its next catch is landing, it leaves that lying on the bank, for a click.
	fishing.set("_wait", 0.0)
	_check(await _until(func() -> bool: return not _app.catches.is_empty(), 30.0), "something bites again")
	caught = _app.catches[0]
	what = "coin" if caught.kind == FishingCatch.Kind.COIN else "boot"
	_app.stop_fishing(stage)
	_check(await _until(func() -> bool: return _app.fishing.is_empty(), 3.0) and stage.brain.state != MateBrain.State.FISH and not stage.brain.playing,
		"Stop fishing: the rod goes and the pond dries up")
	_check(await _until(func() -> bool: return caught.asleep, 8.0) and not caught.carried and _app.catches.has(caught),
		"and the %s it had just caught lies where it came to rest" % what)
	var was := caught.pos
	_input(["click", caught.pos.x, caught.pos.y])
	if caught.kind == FishingCatch.Kind.COIN:
		_check(await _until(func() -> bool: return caught.picked >= 0.0, 2.0), "a click on the coin picks it up")
	else:
		_check(await _until(func() -> bool: return caught.pos.distance_to(was) > 0.2 * stage.brain.height, 2.0), "a click on the boot kicks it")
	# Whatever lies about is made to fade at once, once it lies still again, and again each frame
	# after that: a catch that is knocked (a kicked boot bumping into the mate, say) starts its fade
	# afresh, so as not to fade away while it moves.
	var all_still := func() -> bool:
		for each: FishingCatch in _app.catches:
			if not each.asleep:
				return false
		return true
	await _until(all_still, 8.0)
	var faded_away := func() -> bool:
		for each: FishingCatch in _app.catches:
			each.fading = maxf(each.fading, FishingCatch.FADE_SECONDS)
		return not _app.has_node("Fishing")
	_check(await _until(faded_away, 3.0), "and once nothing lies about, its windows go")
	var trip: WeakRef = weakref(fishing)
	fishing = null
	caught = null
	shown_alone = Callable()  # (it holds the first catch)
	catch_windows = {}
	_check(await _until(func() -> bool: return trip.get_ref() == null, 2.0),
		"and the fishing trip is freed (it once stayed, with its buddy, until the app quit)")

	# ---- Toys: a stick, a bed and a trampoline ----
	await _wait(0.5)
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 3])
	_check(await _until(func() -> bool: return menu.is_open(), 2.0), "the menu opens")
	popup = menu.get("_popup")
	items.clear()
	items.append_array(_menu_items(popup))
	_check(Labels.text("menu.stick") in items and Labels.text("menu.bed") in items and Labels.text("menu.trampoline") in items,
		"and offers the stick, the bed and the trampoline")
	_check(await _close(menu), "and it closes")
	var pokes := [0]
	var count_pokes := func(what: String, _detail: String) -> void:
		if what == "poke":
			pokes[0] += 1
	stage.brain.happened.connect(count_pokes)
	_input(["move", 5, 5])
	_check(stage.brain.poke_with_stick() and await _until(func() -> bool: return stage.brain.stick_t < 0.0, 5.0)
		and pokes[0] == MateBrain.STICK_JABS.size(), "a stick comes and pokes the mate %d times" % pokes[0])
	stage.brain.happened.disconnect(count_pokes)
	_check(stage.brain.bounce() and await _until(func() -> bool: return Engine.max_fps == _frame_rate(2), 2.0),
		"on the trampoline it bounces, and the app draws every frame (%d a second)" % Engine.max_fps)
	_check(await _until(func() -> bool: return stage.brain.toy == MateBrain.Toy.NONE and stage.brain.state != MateBrain.State.BOUNCE, 20.0),
		"after a few bounces it hops off, and the trampoline folds away")
	_check(stage.brain.go_to_bed() and await _until(func() -> bool: return stage.brain.in_bed() and not stage.brain.toy_busy(), 3.0),
		"Go to bed: a bed springs up, and the mate gets in")
	_check(await _until(func() -> bool: return stage.activity() == 0 and Engine.max_fps == _frame_rate(0), 6.0),
		"asleep in bed, the app rests as for any nap (%d frames a second; %s)" % [Engine.max_fps, _busy_with(stage)])
	at = _body_centre(stage)
	_input(["click", at.x, at.y])
	_check(await _until(func() -> bool: return not stage.brain.in_bed() and stage.brain.toy == MateBrain.Toy.NONE, 3.0),
		"a click wakes it: it hops out, and the bed folds away")
	_input(["move", 5, 5])

	# ---- A hat and a colour, from the menu ----
	await _hats_and_colours(stage, menu, resting)

	# ---- The floor, raised from the Settings page ----
	var floor_before := stage.brain.floor_y
	_app.settings.floor_height = 200.0
	_app.apply_settings()
	var raised := func() -> bool:
		return stage.brain.floor_y < floor_before - 150.0 and absf(stage.brain.foot_y - stage.brain.floor_y) < 1.0
	_check(await _until(raised, 2.0), "the floor can be raised, and the mate stands on it")
	_app.settings.floor_height = 0.0
	_app.apply_settings()
	var lowered := func() -> bool:
		return is_equal_approx(stage.brain.floor_y, floor_before) and stage.brain.state != MateBrain.State.FALL \
				and absf(stage.brain.foot_y - floor_before) < 1.0
	_check(await _until(lowered, 4.0), "and lowered again: the mate drops back onto the taskbar")

	# ---- Sizes and characters ----
	var size_before := stage.window.size
	stage.set_scale(1.5)
	await process_frame
	_check(stage.window.size.y > size_before.y * 1.4, "a bigger size makes a bigger window (%s to %s)" % [size_before, stage.window.size])
	stage.set_scale(1.0)
	for id: String in ["pebble", "scarecrow", "jester", "lightbulb", "sherlock", "remix", "kori"]:
		stage.set_character(id)
		await _wait(0.3)
		_check(stage.character.id == id and stage.view.character == stage.character, "it can become %s" % id)

	# ---- More mates, and the dance party ----
	_app.add_mate("dracula")
	_app.add_mate("ember")
	_check(await _until(func() -> bool: return _app.stages.size() == 3 and _app.stages[2].brain.state != MateBrain.State.FALL, 5.0),
		"two more mates arrive, each in a window of its own")
	_check(_app.stages[1].window != stage.window and _app.stages[1].window.visible, "a second mate has its own window")
	_check(_app.meet_ups.mates.size() == 3 and _app.stages.all(func(s: MateStage) -> bool: return _app.meet_ups.mates.has(s.brain)),
		"every mate can meet up with the others")
	if DesktopInfo.can_hide_from_taskbar():
		var out_of_taskbar := func() -> bool:
			return _app.stages.all(func(s: MateStage) -> bool: return DesktopInfo.in_taskbar(s.window) == 0)
		_check(await _until(out_of_taskbar, 3.0), "no mate has a button in the taskbar")
	# A mate in the middle of an action, a pat, a treat or a turn on the trampoline finishes it before
	# it joins the party (see MateBrain.update): the party starts once none is, so that each has 3
	# seconds to join in.
	var free_to_join := func() -> bool:
		for s: MateStage in _app.stages:
			if s.brain.playing or s.brain.state in [MateBrain.State.ACT, MateBrain.State.PET, MateBrain.State.EAT, MateBrain.State.FALL,
					MateBrain.State.BOUNCE]:
				return false
		return true
	await _until(free_to_join, 15.0)
	_app.set_party(true)
	var all_dancing := func() -> bool:
		return _app.stages.all(func(s: MateStage) -> bool: return s.brain.is_dancing())
	var dancing_all := await _until(all_dancing, 3.0)
	var not_dancing := PackedStringArray()
	for s: MateStage in _app.stages:
		if not s.brain.is_dancing():
			not_dancing.append("%s %s%s%s" % [s.character.id, MateBrain.State.keys()[s.brain.state],
				" playing" if s.brain.playing else "", " fishing" if s.brain.is_fishing() else ""])
	_check(dancing_all, "the dance party gets every mate dancing %s" % [not_dancing])
	_check(_app.conductor.session != null and _app.stages.all(func(s: MateStage) -> bool: return s.brain.get("_session") == _app.conductor.session),
		"all in step, in the same dance")
	_app.set_party(false)
	_check(await _until(func() -> bool: return not _app.stages.any(func(s: MateStage) -> bool: return s.brain.is_dancing()), 3.0),
		"and stopping the party stops them")
	var gone_brains: Array[WeakRef] = [weakref(_app.stages[2].brain), weakref(_app.stages[0].brain)]
	_app.remove_mate(_app.stages[2])
	_app.remove_mate(_app.stages[0])  # the main window's mate: the last one takes its place
	await _wait(0.3)
	_check(await _until(func() -> bool: return gone_brains.all(func(r: WeakRef) -> bool: return r.get_ref() == null), 2.0),
		"the brains of the mates taken away are freed (they once stayed until the app quit)")
	_check(_app.stages.size() == 1 and _app.stages[0].window == root and _app.stages[0].character.id == "dracula",
		"removing mates leaves one, in the main window")
	stage = _app.stages[0]
	var pokes_before := _app.achievements.value("pokes")
	stage.brain.poke()
	_check(_app.achievements.value("pokes") == pokes_before + 1,
		"and what that mate does still counts towards the achievements")

	# ---- Tempo and "always on top" ----
	_app.set_tempo(90.0)
	_check(is_equal_approx(_app.clock.get_bpm(), 90.0), "the tempo can be changed")
	_app.set_tempo(120.0)
	_app.set_always_on_top(false)
	_check(not stage.window.always_on_top, "always on top can be switched off")
	_app.set_always_on_top(true)
	_check(stage.window.always_on_top, "and on again")

	# ---- A break reminder ----
	var buddy := stage.character.id
	DesktopInfo.fake = {"input": 0.0}  # (somebody is at the keyboard)
	BreakReminders.change(_app.settings, buddy, {"on": true, "minutes": 15})
	_app.breaks.restart(buddy)
	for _i in range(14 * 12):
		_app.breaks.tick(5.0)
	_check(not stage.reminding() and absf(_app.breaks.seconds_left(buddy) - 60.0) < 1.0, "a break reminder counts down")
	for _i in range(12):
		_app.breaks.tick(5.0)
	_check(stage.reminding() and stage.view.announcing(), "and after 15 minutes the mate reminds")
	menu.open()
	popup = menu.get("_popup")
	_check(popup.get_item_text(0) == Labels.text("menu.break_snooze", {"minutes": BreakReminders.SNOOZE_MINUTES}),
		"its menu offers to remind again in a few minutes")
	popup.hide()
	_app.breaks.snooze(buddy)
	_check(absf(_app.breaks.seconds_left(buddy) - BreakReminders.SNOOZE_MINUTES * 60.0) < 1.0, "which it does")
	await _wait(0.3)
	at = _body_centre(stage)
	_input(["click", at.x, at.y, 1])
	_check(await _until(func() -> bool: return not stage.reminding(), 2.0), "a click on the mate puts the note away")
	DesktopInfo.fake = {"input": BreakReminders.AWAY_SECONDS + 1.0}
	_app.breaks.tick(5.0)
	_check(absf(_app.breaks.seconds_left(buddy) - 15 * 60.0) < 1.0, "time away from the computer counts as a break")
	DesktopInfo.fake = {}
	_app.set_break_reminder(buddy, false)
	_check(_app.breaks.seconds_left(buddy) < 0.0, "and it can be switched off")

	# ---- A reminder: the note a mate holds up, and the Reminders window ----
	var keeper := _app.reminders()
	var links := PackedStringArray()
	keeper.opener = func(link: String) -> void: links.append(link)
	_check(keeper != null and keeper.is_on() and keeper.showing.is_empty() and keeper.book.reminders.is_empty(), "reminders are on, with none to say yet")
	# (A timer of one minute, started a minute ago: up now.)
	keeper.book.add_timer("Tour reminder", 1, false, ReminderBook.now() - 60, "https://example.com/tour")
	keeper.tick()
	var note := keeper.get("_holder") as Window
	_check(not keeper.showing.is_empty() and note != null and await _until(func() -> bool: return note.visible and note.size.x > 100, 3.0),
		"a timer that is up opens a note, in a window of its own")
	await _wait(0.6)
	var mate_body := stage.body_on_screen()
	var note_at := Rect2i(note.position, note.size)
	_check(not note_at.intersects(mate_body) and DisplayServer.screen_get_usable_rect(stage.screen()).encloses(note_at)
		and note.always_on_top and note.unfocusable and note.borderless,
		"the note is clear of the mate, whole on the screen, on top, and never takes the keyboard (note %s, mate %s)" % [note_at, mate_body])
	var pictured := DisplayServer.screen_get_image(note.current_screen)
	if _shots != "" and pictured != null:
		pictured.save_png(_shots.path_join("reminder_note.png"))
	var words := keeper.prompt.title_label
	_check(words.text == "Tour reminder" and words.get_global_rect().size.x > 20.0 and keeper.prompt.open_button.visible,
		"it says what it is about, and offers its link")
	menu.open()
	popup = menu.get("_popup")
	_check(popup.get_item_text(0) == Labels.text("menu.remind_done", {"title": "Tour reminder"}) and popup.get_item_text(1) == Labels.text("remind.open"),
		"the mate's menu starts with the same answers")
	_check(await _close(menu), "and closes")
	# "In 10 min", with a real click.
	var press := func(button: Button) -> void:
		var holder := keeper.get("_holder") as Window  # (the note that is open now)
		var centre := Vector2(holder.position) + button.get_global_rect().get_center() * holder.content_scale_factor
		_input(["click", centre.x, centre.y, 1])
	# The note's buttons keep their clicks even under the mate's own window. That window is far
	# taller than the mate and lies where the note is; nothing says which of the two is in front;
	# and with "Click through empty space" off all of it takes clicks. So: that switch off, and the
	# mate's window put in front of the note (no window manager runs here to do it).
	var snooze_at := Vector2(note.position) + keeper.prompt.snooze_button.get_global_rect().get_center() * note.content_scale_factor
	_app.settings.click_through = false
	_input(["raise", DisplayServer.window_get_native_handle(DisplayServer.WINDOW_HANDLE, stage.window.get_window_id())])
	await _wait(0.4)
	_check(Rect2i(stage.window.position, stage.window.size).has_point(Vector2i(snooze_at)) and stage.note_on_screen == Rect2i(note.position, note.size),
		"the mate's window lies over the note's buttons, in front of it, and knows where the note is (the button at %s, the window %s, the note %s)"
			% [snooze_at, Rect2i(stage.window.position, stage.window.size), stage.note_on_screen])
	press.call(keeper.prompt.snooze_button)
	# (A timer that is put off counts again from now: nothing is kept apart for it.)
	_check(await _until(func() -> bool: return keeper.showing.is_empty(), 3.0) and keeper.book.reminders.size() == 1
		and absi(int(keeper.book.reminders[0]["due"]) - (ReminderBook.utc_now() + 10 * 60)) <= 5 and keeper.book.due(ReminderBook.now()).is_empty(),
		"a click on \"In 10 min\" puts the note away for now, though the mate's window was in front of it and took clicks all over")
	_app.settings.click_through = true
	_check(not stage.note_on_screen.has_area(), "and with the note gone the mate's window takes clicks there again")
	await _wait(0.3)
	keeper.tick(ReminderBook.now() + 10 * 60 + 1)
	note = keeper.get("_holder") as Window
	_check(not keeper.showing.is_empty() and note != null and await _until(func() -> bool: return note.visible and note.size.x > 100, 3.0),
		"ten minutes later it is back")
	await _wait(0.6)
	press.call(keeper.prompt.open_button)
	_check(await _until(func() -> bool: return keeper.showing.is_empty(), 3.0) and links == PackedStringArray(["https://example.com/tour"])
		and keeper.book.reminders.is_empty(), "a click on \"Open the link\" opens it, and the reminder is done")
	# "Turn reminders off" on the note switches every reminder off; the menu switches them on.
	keeper.book.add_timer("Another", 1, false, ReminderBook.now() - 60)
	keeper.tick()
	note = keeper.get("_holder") as Window
	_check(note != null and await _until(func() -> bool: return note.visible and note.size.x > 100, 3.0), "the next reminder opens a note of its own")
	await _wait(0.6)
	press.call(keeper.prompt.off_button)
	_check(await _until(func() -> bool: return not _app.settings.reminders, 3.0) and keeper.showing.is_empty() and not keeper.is_on(),
		"a click on \"Turn reminders off\" switches every reminder off")
	await _wait(1.5)
	_check(keeper.showing.is_empty() and keeper.get("_holder") == null, "and nothing is said while they are off")
	_app.set_reminders(true)
	_check(await _until(func() -> bool: return not keeper.showing.is_empty(), 3.0), "switched on again, what was not answered is said")
	keeper.answer("done")
	_check(keeper.showing.is_empty() and keeper.book.reminders.is_empty(), "and answered")
	# The window with the calendar.
	keeper.book.add_date("Tour date", ReminderBook.now() + 3 * 3600, "daily", ReminderBook.now())
	_app.new_reminder()  # (what "New reminder..." does, first in a mate's menu)
	var reminders_window := _app.get("_reminders_holder") as Window
	_check(reminders_window != null and _app.reminders_view != null
		and await _until(func() -> bool: return reminders_window.visible and _on_screen(reminders_window) > 0.9, 5.0),
		"the Reminders window opens, and reaches the screen whole")
	_check(await _until(func() -> bool: return _app.reminders_view.title_edit.has_focus(), 2.0),
		"opened for a new reminder, the cursor is in its title, ready to type")
	var view := _app.reminders_view
	_check(view.day_buttons.size() == 42 and view.coming_list.item_count >= 1 and view.own_list.item_count == 1
		and view.month_label.text == ReminderText.month(view.shown_year, view.shown_month) and view.master_switch.button_pressed,
		"with this month, what is coming up, and the reminder just made: %s" % view.month_label.text)
	if _shots != "":
		reminders_window.get_texture().get_image().save_png(_shots.path_join("reminders_window.png"))
	# "Custom colour..." in the form: Godot's colour picker, in a window of its own.
	var colours := view.colour_option
	colours.select(colours.item_count - 1)
	colours.item_selected.emit(colours.item_count - 1)
	var picker := view.colour_picker
	var colour_dialog := picker.get_parent() as ConfirmationDialog if picker != null else null
	_check(colours.get_item_text(colours.item_count - 1) == Labels.text("remind.colour_pick") and picker != null and colour_dialog != null
		and await _until(func() -> bool: return colour_dialog.visible and _on_screen(colour_dialog) > 0.9, 5.0)
		and not picker.edit_alpha and colours.selected == 0,
		"\"Custom colour...\" opens the colour picker in a window of its own, whole on the screen")
	if colour_dialog != null:
		picker.color = Color("12abef")
		if _shots != "":
			await _wait(0.4)
			colour_dialog.get_texture().get_image().save_png(_shots.path_join("reminders_colour_picker.png"))
		colour_dialog.get_ok_button().pressed.emit()
	_check(await _until(func() -> bool: return view.colour_picker == null, 3.0) and view.colour_picked_in(colours) == "#12abef"
		and colours.get_item_text(colours.selected) == Labels.text("remind.colour_custom", {"hex": "#12abef"})
		and colours.get_item_icon(colours.selected) == ReminderColours.dot("#12abef"),
		"and OK chooses the colour picked: the list shows it, with its dot (%s)" % colours.get_item_text(colours.selected))
	if _shots != "":
		(view.get("_scroll") as ScrollContainer).ensure_control_visible(colours)
		await _wait(0.4)
		reminders_window.get_texture().get_image().save_png(_shots.path_join("reminders_custom_colour.png"))
		(view.get("_scroll") as ScrollContainer).scroll_vertical = 0
	colours.select(0)
	colours.item_selected.emit(0)
	# "Who tells you": a little dance is picked, and "Try it now" pressed with a real click.
	var offered: PackedStringArray = view.get("_teller_ids")
	_check(view.teller_option.selected == 0 and view.act_option.selected == 0 and offered.has(stage.character.id)
		and keeper.book.options["teller"] == "" and keeper.book.options["act"] == MateBrain.ACT_HOP,
		"out of the box whichever buddy is free says a reminder, with a hop, and this buddy can be picked")
	view.act_option.select(1)
	view.act_option.item_selected.emit(1)
	var scroller: Node = view.try_button.get_parent()
	while scroller != null and not scroller is ScrollContainer:
		scroller = scroller.get_parent()
	(scroller as ScrollContainer).ensure_control_visible(view.try_button)
	# (The mate stands where it likes, and a click on it is a click on it: it is put to one side.)
	stage.brain.place(area.position.x + area.size.x * 0.78, stage.brain.floor_y)
	# (On an X server with no window manager nothing gives a new window the keyboard. Its first
	# click does, and a button held down by that same click is let go of as the keyboard comes:
	# it never hears the click end. A window manager gives a window the keyboard as it opens, so
	# a first click on the window's empty corner stands in for that.)
	_input(["click", reminders_window.position.x + 3, reminders_window.position.y + 3, 1])
	await _wait(0.6)
	stage.brain.stop_dance()
	var line_was_below := not (scroller as ScrollContainer).get_global_rect().intersects(view.who_status.get_global_rect())
	var try_at := Vector2(reminders_window.position) + view.try_button.get_global_rect().get_center() * reminders_window.content_scale_factor
	_input(["click", try_at.x, try_at.y, 1])
	_check(keeper.book.options["act"] == MateBrain.ACT_DANCE
		and await _until(func() -> bool: return view.who_status.text != "" and stage.brain.is_dancing(), 3.0)
		and view.who_status.text == Labels.text("remind.who_tried", {"name": stage.character.display_name}),
		"with a little dance picked, a click on \"Try it now\" has the buddy dance, and says who showed it: \"%s\"" % view.who_status.text)
	await _wait(0.4)
	_check(line_was_below and (scroller as ScrollContainer).get_global_rect().encloses(view.who_status.get_global_rect()),
		"and the page has gone to that line, which was below what the window showed")
	if _shots != "":
		reminders_window.get_texture().get_image().save_png(_shots.path_join("reminders_who_tells_you.png"))
	stage.brain.stop_dance()
	view.act_option.select(0)
	view.act_option.item_selected.emit(0)
	_check(keeper.book.options["act"] == MateBrain.ACT_HOP and view.who_status.text == "", "and a hop is picked again")
	_app.close_reminders()
	reminders_window = null  # (it is freed as it closes: nothing here holds on to it)
	_check(await _until(func() -> bool: return _app.get("_reminders_holder") == null, 3.0) and _app.reminders_view == null, "and closes")
	for reminder in keeper.book.reminders.duplicate():
		keeper.book.remove(reminder["id"])
	keeper.opener = Callable()
	# ---- Up on another program's window (a pretend one: DesktopInfo.fake) ----
	await _perching(stage, menu)

	# ---- A timer and a focus session ----
	await _timers(stage, menu)

	# ---- Stepping aside for a full-screen game (a pretend one: DesktopInfo.fake) ----
	await _aside_for_games(stage)

	# ---- Buddy Studio, every tab ----
	_app.open_studio("settings", stage)
	var studio: Node = _app.get("_studio")
	var holder: Window = _app.get("_studio_holder")
	_check(studio != null and holder != null and await _until(func() -> bool: return holder.visible, 2.0), "Buddy Studio opens in a window")
	# (Drawn only when it changes, it must still reach the screen whole, at its full size, as soon as
	# it opens. See DrawWhenChanged.)
	var studio_shown := func() -> bool: return _on_screen(holder) > 0.97
	_check(await _until(studio_shown, 3.0), "and the screen shows all of it at once (%.0f%% of it)" % [100.0 * _on_screen(holder)])
	# (Godot draws a window that is left to it on every frame it draws any window: Studio's is set
	# back to "not drawn" after each time it is drawn. See DrawWhenChanged.)
	var left_alone := func() -> bool:
		return RenderingServer.viewport_get_update_mode(holder.get_viewport_rid()) == RenderingServer.VIEWPORT_UPDATE_DISABLED
	_check(await _until(left_alone, 3.0), "Buddy Studio's window is left to DrawWhenChanged, not drawn by Godot on every frame")
	var drawn_in := await _drawn_while_dancing(holder)
	_check(drawn_in[0] >= 10 and drawn_in[1] * 3 < drawn_in[0],
		"while a mate dances, Studio's window is drawn in %d of the %d frames drawn" % [drawn_in[1], drawn_in[0]])

	# ---- Another language, from the Settings page ----
	var page: Node = studio.call("tab", "settings")
	var codes: PackedStringArray = page.get("_language_codes")
	page.call("_on_language_selected", codes.find("ja"))
	await _wait(0.5)
	var titled: TabContainer = studio.get("_tabs")
	_check(Labels.language() == "ja" and _app.settings.language == "ja" and titled != null
		and titled.get_tab_title(0) == Labels.read_translation("ja")["studio.tab_settings"],
		"Japanese can be chosen, and Buddy Studio is made again in it (%s)" % (titled.get_tab_title(0) if titled != null else "-"))
	page = studio.call("tab", "settings")
	page.call("_on_language_selected", 0)
	await _wait(0.5)
	titled = studio.get("_tabs")
	_check(_app.settings.language == "" and titled != null and titled.get_tab_title(0) == Labels.text("studio.tab_settings")
		and Labels.language() == Labels.resolve(""), "and back to the computer's language")
	var last_seen: Image = null
	for tab: String in studio.get("TABS"):
		studio.call("show_tab", tab)
		await _wait(0.4)
		var tabs: TabContainer = studio.get("_tabs")
		var shown: Array = studio.get("_shown")
		_check(shown[tabs.current_tab] == tab and studio.call("tab", tab) != null, "the %s tab opens" % tab)
		# What the window shows, as it was last drawn: drawn only when something in it changes, it
		# still shows each tab as it opens.
		var seen := holder.get_texture().get_image()
		_check((last_seen == null or seen.get_data() != last_seen.get_data()) and _on_screen(holder) > 0.97,
			"and the window shows it, on the screen too")
		last_seen = seen
		if _shots != "":
			seen.save_png(_shots.path_join("studio_%s.png" % tab))
	_check(await _until(func() -> bool: return Engine.max_fps == _app.settings.fps_limit(), 1.0),
		"the frame rate is the full Smoothness while Buddy Studio is open (%d)" % Engine.max_fps)
	# (Opened while a mate dances: a frame is drawn at once then, before the system has given the
	# new window its size, which drawn only once left it half drawn on the screen.)
	_app.set_party(true)
	await _wait(1.0)
	_app.open_race()
	var race_window: Window = _app.get("_race_holder")
	_check(await _until(func() -> bool: return _on_screen(race_window) > 0.97, 3.0),
		"the race's window, opened while a mate dances, reaches the screen whole (%.0f%% of it)" % [100.0 * _on_screen(race_window)])
	_app.set_party(false)
	drawn_in = await _drawn_while_dancing(race_window)
	_check(drawn_in[0] >= 10 and drawn_in[1] * 3 < drawn_in[0],
		"and so is the race's, before a race (%d of %d)" % [drawn_in[1], drawn_in[0]])
	_app.close_race()
	_app.open_help(HelpPages.ABOUT_ID, stage)
	await _wait(0.3)
	_app.close_studio()
	_check(await _until(func() -> bool: return _app.get("_studio") == null, 1.0), "and it closes")

	# ---- New buddies: a GIF dropped on the mate, and a picture left in the inbox ----
	var library := _app.library
	var folders_before := _folders(library)
	var frames: Array[Image] = []
	for i in range(6):
		var picture := Image.create(48, 64, false, Image.FORMAT_RGBA8)
		picture.fill_rect(Rect2i(8 + i * 2, 10, 24, 46), Color(0.2 + i * 0.1, 0.6, 0.9))
		frames.append(picture)
	var dropped := ProjectSettings.globalize_path("user://_tour/Tour Gif Buddy.gif")
	DirAccess.make_dir_recursive_absolute(dropped.get_base_dir())
	GifEncoder.save(frames, PackedFloat64Array([0.1, 0.1, 0.1, 0.1, 0.1, 0.1]), dropped)
	stage.window.files_dropped.emit(PackedStringArray([dropped]))
	var became_it := func() -> bool: return stage.character.display_name == "Tour Gif Buddy"
	_check(await _until(became_it, 10.0), "a GIF dropped on the mate becomes a buddy, and the mate turns into it (%s)" % stage.character.id)
	var inbox := BuddyConfig.current().inbox()
	BuddyImporter.ensure_inbox(inbox)
	var done := inbox.path_join(BuddyImporter.DONE)
	var done_before := DirAccess.get_files_at(done)
	frames[0].save_png(inbox.path_join("Inbox Buddy.png"))
	_app.check_inbox()
	var in_library := func() -> bool: return _has_buddy(library, "Inbox Buddy")
	_check(await _until(in_library, 10.0), "a picture left in the inbox is added as a buddy")
	var moved := Array(DirAccess.get_files_at(done)).filter(func(f: String) -> bool: return not done_before.has(f))
	_check(moved == ["Inbox Buddy.png"] and not FileAccess.file_exists(inbox.path_join("Inbox Buddy.png")),
		"and moved into the inbox's _done folder (%s)" % [moved])
	stage.set_character("dracula")

	# ---- Characters reloaded ----
	_app.reload_characters()
	await _wait(0.5)
	_check(stage.character != null and stage.character.id == "dracula", "reloading the characters keeps each mate's own")

	# What the tour added is removed again (the buddies, the picture moved out of the inbox and
	# the GIF it dropped): it leaves nothing behind on the computer it runs on.
	var made := Array(_folders(library)).filter(func(f: String) -> bool: return not folders_before.has(f))
	_check(made.size() == 2 and made.all(func(f: String) -> bool: return f.begins_with("user://")),
		"the tour made two buddies, both in the user's folder (%s)" % [made])
	for folder: String in made:
		if folder.begins_with("user://"):
			BuddyImporter._remove_tree(folder)
	for file: String in moved:
		DirAccess.remove_absolute(done.path_join(file))
	BuddyImporter._remove_tree("user://_tour")
	_app.reload_characters()
	await _wait(0.3)
	_check(_folders(library) == folders_before, "and they are removed again")

	print("\n%d passed, %d failed" % [_passed, _failed])
	_stop_input()
	_app.quit()
	quit(1 if _failed > 0 else 0)
