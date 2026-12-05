extends SceneTree
## The desktop app, started for real in a window and used the way a person would: real mouse
## clicks, double-clicks, a drag and a throw (through x11_input.py, next to this file), the
## right-click menu, a game of hide and seek, fishing, the toys, several mates, the dance party,
## sizes, characters, Buddy Studio and every one of its tabs, and the frame rate dropping while the
## mates are quiet.
##
## The headless checks (tests/run_tests.gd) cannot open windows; this does. Linux with X11 or
## Xvfb only, as the mouse is driven through X:
## [codeblock]
## xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . -s tests/desktop/desktop_tour.gd -- --fresh
## [/codeblock]
## With SHOT_DIR set, it saves a screenshot of each Buddy Studio tab there. It quits with 0 when
## every check passed and 1 otherwise.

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
	_check(stage.character.id == "hana", "a fresh start begins with Hana, the buddy a new mate starts as (%s)" % stage.character.id)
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

	# ---- The right-click menu (Kori's: Hana has no actions, so her menu has no Actions) ----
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
	for i in range(popup.item_count):
		items.append(popup.get_item_text(i))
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
	for i in range(popup.item_count):
		items.append(popup.get_item_text(i))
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
	for i in range(popup.item_count):
		items.append(popup.get_item_text(i))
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
	for i in range(popup.item_count):
		items.append(popup.get_item_text(i))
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
	for i in range(popup.item_count):
		items.append(popup.get_item_text(i))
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
	press.call(keeper.prompt.snooze_button)
	# (A timer that is put off counts again from now: nothing is kept apart for it.)
	_check(await _until(func() -> bool: return keeper.showing.is_empty(), 3.0) and keeper.book.reminders.size() == 1
		and absi(int(keeper.book.reminders[0]["due"]) - (ReminderBook.utc_now() + 10 * 60)) <= 5 and keeper.book.due(ReminderBook.now()).is_empty(),
		"a click on \"In 10 min\" puts the note away for now")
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
	_app.open_reminders()
	var reminders_window := _app.get("_reminders_holder") as Window
	_check(reminders_window != null and _app.reminders_view != null
		and await _until(func() -> bool: return reminders_window.visible and _on_screen(reminders_window) > 0.9, 5.0),
		"the Reminders window opens, and reaches the screen whole")
	var view := _app.reminders_view
	_check(view.day_buttons.size() == 42 and view.coming_list.item_count >= 1 and view.own_list.item_count == 1
		and view.month_label.text == ReminderText.month(view.shown_year, view.shown_month) and view.master_switch.button_pressed,
		"with this month, what is coming up, and the reminder just made: %s" % view.month_label.text)
	if _shots != "":
		reminders_window.get_texture().get_image().save_png(_shots.path_join("reminders_window.png"))
	_app.close_reminders()
	reminders_window = null  # (it is freed as it closes: nothing here holds on to it)
	_check(await _until(func() -> bool: return _app.get("_reminders_holder") == null, 3.0) and _app.reminders_view == null, "and closes")
	for reminder in keeper.book.reminders.duplicate():
		keeper.book.remove(reminder["id"])
	keeper.opener = Callable()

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
