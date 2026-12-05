extends SceneTree
## Automatic checks for the engine, the character system and the toolkit. Run them from the project
## folder with:
## [codeblock]
## godot --headless --import            # once, so Godot knows every class
## godot --headless -s tests/run_tests.gd
## [/codeblock]
## Every check prints "ok" or "FAIL"; the run ends with a summary, and the exit code is 0
## only if everything passed (handy for automatic builds). A script error while the checks run
## (a "SCRIPT ERROR" line) fails the run too: on any thread, and also in what the checks leave
## for later, such as calls deferred to the end of a frame and background work still under way
## at the end (see _end_run).

var _passed := 0
var _failed := 0
var _frames_run := 0
var _fit_form: Control  # see _start_text_fit()
## Counts the script errors while the checks run (see the last check, in _end_run).
var _script_errors := ScriptErrorCounter.new()
# The time the perching checks' clock reads (see _perch_run).
var _perch_now := [0.0]
## Set by a call the window checks' frame leaves for its end: whether script errors were still
## counted when it ran (see _watch_what_is_left).
var _left_for_later_counted := false
## Set by a piece of background work posted just before the end: whether script errors were
## still counted when it finished (see _end_run).
var _last_work_counted := false
## The instance id of the scale follower of a window freed in the frame it was shown in (see
## _test_settings_page_fixes and _leave_nothing_behind); 0 until then.
var _brief_follower := 0

## Scratch folder for the toolkit tests; deleted again at the end.
const SCRATCH := "user://_tests"


## Counts script errors: the "SCRIPT ERROR" lines, such as an index past the end of an array in a
## check or in the code it checks. Such an error stops only the function it happens in, and the
## run goes on, so without this a check cut short there could pass unnoticed. Other errors
## ("ERROR" lines, which some checks cause on purpose with bad input) and warnings are not counted.
class ScriptErrorCounter extends Logger:
	## How many script errors there have been since it was added (see [method OS.add_logger]),
	## apart from those a check caused on purpose and said were coming (see [method expect]).
	var count := 0
	## Godot may report errors from any thread.
	var _lock := Mutex.new()
	## False once [method stop_counting] has been called.
	var _counting := true
	## How many more script errors are expected (see [method expect]).
	var _expected := 0
	## How many of the expected ones have come in so far.
	var _expected_came := 0

	## Counts the error if [param error_type] says it is a script error (Godot calls this for every
	## error and warning), in [member count] unless one is expected just now.
	func _log_error(_function: String, _file: String, _line: int, _code: String, _rationale: String,
			_editor_notify: bool, error_type: int, _script_backtraces: Array[ScriptBacktrace]) -> void:
		if error_type == ERROR_TYPE_SCRIPT:
			_lock.lock()
			if _expected > 0:
				_expected -= 1
				_expected_came += 1
			else:
				count += 1
			_lock.unlock()

	## Says that the next [param n] script errors are caused on purpose by the check about to run,
	## so they are not counted in [member count]. One more than that is counted there as usual.
	## The check then calls [method stop_expecting] to see that exactly [param n] came in.
	func expect(n: int) -> void:
		_lock.lock()
		_expected = n
		_expected_came = 0
		_lock.unlock()

	## How many of the errors said to be coming by [method expect] came in. No more are expected
	## after this: any other one is counted in [member count] again.
	func stop_expecting() -> int:
		_lock.lock()
		var came := _expected_came
		_expected = 0
		_expected_came = 0
		_lock.unlock()
		return came

	## Takes the counter out of Godot's loggers: nothing is counted after this.
	func stop_counting() -> void:
		OS.remove_logger(self)
		_lock.lock()
		_counting = false
		_lock.unlock()

	## True until [method stop_counting]. Safe to ask from any thread.
	func is_counting() -> bool:
		_lock.lock()
		var counting := _counting
		_lock.unlock()
		return counting


func _initialize() -> void:
	OS.add_logger(_script_errors)
	print("Buddy Studio Desktop tests")
	# Known settings, so nothing in this computer's user folder (its own buddies, renamed
	# labels, settings) can change what the tests see.
	var config := BuddyConfig.new()
	config.characters_search = PackedStringArray(["res://characters"])
	BuddyConfig.use(config)
	Labels.set_overrides({})
	_test_ease()
	_test_moves()
	_test_sessions()
	_test_settings()
	_test_loader_helpers()
	_test_kori()
	_test_ember()
	_test_lightbulb()
	_test_sherlock()
	_test_dracula()
	_test_pebble()
	_test_scarecrow()
	_test_jester()
	_test_frankie()
	_test_biscuit()
	_test_mochi()
	_test_twiga()
	_test_kibo()
	_test_hana()
	_test_bard_and_swordsman()
	_test_image_template()
	_test_sprite_maps()
	_test_clip_check()
	_test_background_work()
	_test_letting_go_mid_work()
	_test_closing_mid_work()
	_test_painter()
	_test_remix()
	_test_brain()
	_test_actions()
	_test_meet_ups()
	_test_floor()
	_test_perching()
	_test_break_reminders()
	_test_timers()
	_test_labels()
	_test_languages()
	_test_help()
	_test_config()
	_test_command_line()
	_test_gif()
	_test_exporter()
	_test_ai_prompt()
	_test_ai_keys()
	_test_saving()
	_test_characters_folder()
	_test_platform()
	_test_user_files()
	_test_hardening()
	_test_frame_rate()
	_test_sound()
	_test_godot_48()
	_test_achievements()
	_test_features()
	_test_petting_and_treats()
	_test_toys()
	_test_hats_and_colours()
	_test_gestures()
	_test_steam()
	_test_autostart()
	_test_desktop()
	_test_taskbar()
	_test_redraws()
	_test_resting_stage()
	_test_desktop_stage()
	_test_aside_for_games()
	_test_drawing_in_one_go()
	_test_drawing_on_the_canvas()
	_test_drawn_in_place()
	_test_drawing_arcs_in_one_piece()
	_test_solid_arc_coverage()
	_test_settings_fixes()
	_test_mate_collisions()
	_test_bumped_windows()
	_test_dancing_mates()
	_test_hide_and_seek()
	_test_hide_and_seek_mates()
	_test_hide_and_seek_app()
	_test_hide_and_seek_switched_off()
	_test_race()
	_test_fishing()
	_test_fishing_catches()
	_test_fishing_catches_more()
	_test_fishing_props()
	_test_fishing_fetch()
	_test_put_away_clips()
	_test_fishing_app()
	_test_fishing_in_a_room()
	_test_fishing_with_others()
	_test_fishing_app_more()
	_test_fishing_shown()
	_test_fishing_in_a_hat()
	_test_nothing_kept_alive()


## The rest of the checks put windows together, which needs the scene tree to be running; it
## is not yet in _initialize, so they run in the first frame instead. The run ends a few frames
## later: one check looks at text Godot lays out as it draws, and what they leave for later in
## that frame (calls deferred to its end, the windows they free then, and what those windows
## still do in it) runs while script errors are counted.
func _process(_delta: float) -> bool:
	_frames_run += 1
	if _frames_run == 1:
		_test_studio()
		_test_screen_scale()
		_test_importer()
		_test_character_editing()
		_test_settings_page_fixes()
		_test_settings_options()
		_test_race_in_the_app()
		_test_features_on_the_settings_page()
		_test_looks_on_the_settings_page()
		_start_text_fit()
		_watch_what_is_left()
	if _frames_run < 4:
		return false
	_finish_text_fit()
	_leave_nothing_behind()
	_end_run()
	return true


## Nothing the checks made is left over when Godot shuts down (which it reports as leaked): the
## scale follower of a window freed in the frame it was shown in, which was to be added to the
## window at the end of that frame (see _test_settings_page_fixes), was freed then instead; and the
## switched-off Steam the Studio asked for, a node nothing holds, is let go of, here, as it would be
## as the program ends (whatever started it: a job run from the command line, Buddy Studio on its
## own...). One with a parent (the app's own) is left alone: it goes with its parent.
func _leave_nothing_behind() -> void:
	print("Nothing left over at exit")
	_check(_brief_follower != 0 and not is_instance_valid(instance_from_id(_brief_follower)),
		"a window freed in the frame it was shown in takes its scale follower with it")
	var made := SteamService.current()
	var at_the_end := root.tree_exiting.is_connected(SteamService.let_go)
	var own := SteamService.new()
	root.add_child(own)
	SteamService.use(own)
	SteamService.let_go()
	var own_kept := is_instance_valid(own) and SteamService.current() == own
	SteamService.use(made)
	SteamService.let_go()
	_check(at_the_end and own_kept and not is_instance_valid(made),
		"the switched-off Steam made for want of one set up is let go of as the program ends (%s), or sooner when asked, and one with a parent is not" % at_the_end)
	own.free()


## Leaves a call for the end of this frame, as the window checks do, so that the last checks can
## tell that such calls still run while script errors are counted.
func _watch_what_is_left() -> void:
	(func() -> void: _left_for_later_counted = _script_errors.is_counting()).call_deferred()


## Ends the run: waits for the background work still under way (Godot cannot quit while some is
## queued, and the run fails if some does not finish), and only then stops counting script
## errors, so that one in that work fails the run too. Then the summary, and the exit code.
func _end_run() -> void:
	var last := BackgroundWork.post(func() -> void:
		OS.delay_msec(50)
		_last_work_counted = _script_errors.is_counting(), "the last piece of background work")
	var stopped := BackgroundWork.stop()
	BackgroundWork.forget(last)  # (done by now: stop() waited for it)
	_check(stopped, "all background work had finished by the end (%d still running)" % BackgroundWork.running())
	_script_errors.stop_counting()
	_check(_left_for_later_counted and _last_work_counted,
		"what the checks left for later ran while script errors were still counted: a call deferred to the end of their frame (%s), and background work still under way at the end (%s)"
			% [_left_for_later_counted, _last_work_counted])
	_check(_script_errors.count == 0, "no script error happened while the checks ran (%d)" % _script_errors.count)
	print("")
	print("%d passed, %d failed" % [_passed, _failed])
	quit(0 if _failed == 0 else 1)


func _check(condition: bool, what: String) -> void:
	if condition:
		_passed += 1
		print("  ok    ", what)
	else:
		_failed += 1
		print("  FAIL  ", what)


func _near(a: float, b: float, what: String, tolerance: float = 0.0001) -> void:
	_check(absf(a - b) <= tolerance, "%s (%f vs %f)" % [what, a, b])


func _test_ease() -> void:
	print("Ease")
	_near(Ease.in_out(0.5), 0.5, "in_out is half way at the middle")
	_near(Ease.in_out(-1.0), 0.0, "in_out clamps below 0")
	_near(Ease.out_back(1.0), 1.0, "out_back ends at 1")
	_near(Ease.frac(3.25), 0.25, "frac")
	_near(Ease.frac(-0.25), 0.75, "frac of a negative number")
	_near(Ease.span(3.0, 2.0, 4.0), 0.5, "span")
	_near(Ease.arc(0.5), 1.0, "arc peaks in the middle")
	_near(Ease.decay(-1.0, 5.0), 0.0, "decay is 0 before it starts")
	_near(Ease.wrap_degrees(540.0), 180.0, "wrap 540")
	_near(Ease.wrap_degrees(-180.0), 180.0, "wrap -180")
	_near(Ease.wrap_degrees(-190.0), 170.0, "wrap -190")


func _test_moves() -> void:
	print("Moves")
	var all := Moves.all()
	_check(all.size() == 15, "15 built-in moves")
	var ids := {}
	for move in all:
		ids[move.id] = true
		for t in [0.0, 0.37, 1.0, move.beats * 0.5, move.beats - 0.01, move.beats]:
			var f := move.evaluate(t, 1)
			var g := move.evaluate(t, -1)
			if f == null or g == null or is_nan(f.body.x) or is_nan(g.body.lean):
				_check(false, "%s gives a pose at beat %f" % [move.id, t])
	_check(ids.size() == 15, "move ids are unique")
	_near(Moves.find("moonwalk").net_travel(1), 0.24 * (6.0 - 0.14 * sin(6.0 * TAU)), "moonwalk travels as far as the original")
	_near(Moves.find("cartwheel").net_travel(-1), -1.15, "cartwheel travels left when asked")
	_check(Moves.find("strut").travels and not Moves.find("bounce").travels, "travelling moves are marked")
	_check(Moves.find("nope") == null, "an unknown id finds nothing")
	for routine in Routine.all():
		_check(routine.resolve().size() == routine.move_ids.size(), "routine '%s' finds all its moves" % routine.display_name)


func _test_sessions() -> void:
	print("Dance sessions")
	var list: Array[DanceMove] = [Moves.find("bounce"), Moves.find("strut")]
	var s := DanceSession.from_list(10.0, list)
	_check(s.current.id == "bounce", "starts with the first move")
	s.update(14.5)
	_check(s.current.id == "strut" and s.serial == 1 and is_equal_approx(s.start_beat, 14.0), "moves on after 4 beats")
	s.update(22.0)
	_check(s.finished, "finishes after the last move")
	var empty: Array[DanceMove] = []
	_check(DanceSession.from_list(0.0, empty) == null, "an empty list makes no session")

	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var pool := func() -> Array[DanceMove]: return Moves.all()
	var endless := DanceSession.endless(0.0, pool, rng)
	var repeats := 0
	var last := endless.current
	var serial := endless.serial
	for beat in range(1, 400):
		endless.update(float(beat) + 0.01)
		# The serial goes up each time a new move starts (some moves last 8 beats).
		if endless.serial != serial:
			serial = endless.serial
			if endless.current == last:
				repeats += 1
			last = endless.current
	_check(not endless.finished and repeats == 0, "an endless session never repeats a move twice running")

	var clock := BeatClock.new()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	clock.set_bpm(120.0)
	now[0] = 2.0
	_near(clock.beat(), 4.0, "120 BPM is 2 beats a second")
	clock.set_bpm(60.0)
	now[0] = 4.0
	_near(clock.beat(), 6.0, "changing the tempo carries on from the current beat")


func _test_settings() -> void:
	print("Settings")
	var s := AppSettings.new()
	s.persist = false
	_check(s.move_enabled("backflip"), "moves start switched on")
	s.set_move_enabled("Backflip", false)
	_check(not s.move_enabled("backflip") and s.built_in_moves().size() == Moves.all().size() - 1, "switching a move off")
	for move in Moves.all():
		s.set_move_enabled(move.id, false)
	_check(s.built_in_moves().size() == Moves.all().size(), "with every move off, all count as on")
	var m := MateSettings.from_dict({"character": "remix", "scale": 9})
	_check(m.character == "remix" and is_equal_approx(m.scale, 4.0), "mate settings are read and kept in range")


func _test_loader_helpers() -> void:
	print("Pack loader helpers")
	_check(SpritePackLoader.normalise_key("Walk Cycle_8x1") == ["dance_walk_cycle", 8, 1],
		"sheet size is read from the name, and an unknown name becomes a dance")
	_check(SpritePackLoader.normalise_key("walk_8x1") == ["walk", 8, 1], "walk_8x1 is the walk clip")
	_check(SpritePackLoader.normalise_key("Standing")[0] == "idle", "aliases")
	_check(SpritePackLoader.normalise_key("spin")[0] == "dance_spin", "unknown names become dances")
	_check(SpritePackLoader.pretty_name("dance_ice_skate") == "Ice Skate", "pretty names")
	var json: Variant = SpritePackLoader.parse_json("{\n // note\n \"a\": [1, 2,], /* x */ \"b\": \"//not a comment\",\n}")
	_check(json is Dictionary and (json as Dictionary)["b"] == "//not a comment" and (json as Dictionary)["a"].size() == 2,
		"character.json may have comments and trailing commas")
	# Loading shares the frames out over threads; the answers must come back in frame order.
	var many: Array[Image] = []
	for i in range(37):
		many.append(Image.create(1 + i, 1, false, Image.FORMAT_RGBA8))
	var widths := Parallel.map(many, func(image: Image) -> int: return image.get_width())
	_check(widths == range(1, 38), "frames worked on by several threads come back in order")
	# Loading a clip, and packing and unpacking GIFs, give exactly the same answer on one thread.
	var clip_src: Dictionary = SpritePackLoader.describe_pack("res://characters/sherlock")
	var exported: FrameExporter.Clip = FrameExporter.clip_frames("res://characters/sherlock", "dance_violin_solo")
	var results := []
	for threaded in [true, false]:
		Parallel.enabled = threaded
		var loaded: SpriteClip = SpritePackLoader.decode_clip("res://characters/sherlock", clip_src["sources"]["dance"],
			clip_src["options"], 0.0, 1.0)
		var first: Image = loaded.get("_images")[0]
		var last: Image = loaded.get("_images")[loaded.frame_count() - 1]
		var gif := GifEncoder.encode(exported.frames, exported.durations)
		var back: GifDecoder.Decoded = GifDecoder.decode(gif)
		results.append([first.get_data(), last.get_data(), loaded.frame_count(), gif, back.frames[17].get_data(), back.durations])
	Parallel.enabled = true
	_check(results[0] == results[1], "loading a clip and packing and unpacking a GIF on several threads gives exactly the same result")
	var sorted := SpritePackLoader.natural_sort(PackedStringArray(["f10.png", "f2.png", "F1.png"]))
	_check(sorted == PackedStringArray(["F1.png", "f2.png", "f10.png"]), "natural sort order")


func _test_kori() -> void:
	print("Kori (picture character)")
	var result: Variant = SpritePackLoader.load_pack("kori", "res://characters/kori")
	_check(result is SpriteCharacter, "Kori loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var kori: SpriteCharacter = result
	_check(kori.load_now(true) and kori.problem() == "", "every clip of Kori decodes")
	_check(kori.display_name == "Kori" and is_equal_approx(kori.preferred_height, 150.0), "name and height")
	_check(kori.clip_names().size() == 13, "thirteen clips (two of them for fishing)")
	var dance_names := _dance_names(kori)
	_check(dance_names == ["Cool Moves", "Brr!", "Ice Skate", "Meltdown"], "dances in order: %s" % [dance_names])
	_check(kori.action_clips.size() == 1 and kori.action_clips[0].id == "action_skate_off"
		and kori.action_clips[0].display_name == "Skate Off" and kori.action_clips[0].travel != null,
		"and one action, Skate Off, that goes somewhere")
	var idle := kori.get_clip("idle").frames(true)
	_check(idle.frame_count() == 83 and is_equal_approx(idle.duration(), 10.0), "idle has 83 frames over 10 s")
	_check(is_equal_approx(kori.get_clip("dance_brr").seconds, 1.0), "Brr! lasts a second")
	kori.close()


func _test_sherlock() -> void:
	print("Sherlock (picture character made from one picture with tools/paper_puppet.py)")
	var result: Variant = SpritePackLoader.load_pack("sherlock", "res://characters/sherlock")
	_check(result is SpriteCharacter, "Sherlock loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var sherlock: SpriteCharacter = result
	_check(sherlock.load_now(true) and sherlock.problem() == "", "every clip of Sherlock decodes")
	_check(sherlock.display_name == "Sherlock" and is_equal_approx(sherlock.preferred_height, 172.0) and sherlock.clip_names().size() == 12,
		"name, height and twelve clips (two of them for fishing)")
	var dance_names := _dance_names(sherlock)
	_check(dance_names == ["Glass Wave", "Elementary!", "On the Case", "Violin Solo"], "dances in order: %s" % [dance_names])
	# Between the things he does he stands still, and a frame that stays is saved once.
	var idle := sherlock.get_clip("idle").frames(true)
	_check(idle.frame_count() == 166 and is_equal_approx(idle.duration(), 8.0), "idle has 166 frames over 8 s")
	_check(is_equal_approx(sherlock.get_clip("dance_violin_solo").seconds, 4.0), "Violin Solo lasts four seconds")
	# His own dances are saved at fewer pixels, to keep their memory down, and drawn back up to full size.
	var case := sherlock.get_clip("dance_on_the_case")
	_check(is_equal_approx(case.seconds, 9.6) and absf(case.frames(true).scale - 1.0 / 0.6) < 0.001,
		"On the Case lasts 9.6 s and is drawn at 1/0.6 of its saved size")
	_check(_unshrunk(sherlock), "no clip of Sherlock is shrunk on loading")
	_check(_thirty_a_second(sherlock), "every clip of Sherlock is drawn at 30 frames a second")
	_check(_plays_unevenly(sherlock, 30) == [] and _plays_unevenly(sherlock, 60) == [],
		"at 30 and at 60 frames a second the app shows every picture of every clip, each for its own time: %s %s"
		% [_plays_unevenly(sherlock, 30), _plays_unevenly(sherlock, 60)])
	_check(_no_stray_pictures("res://characters/sherlock") == [], "no picture is left in Sherlock's folder that his character.json does not use: %s"
		% [_no_stray_pictures("res://characters/sherlock")])
	sherlock.close()


func _test_dracula() -> void:
	print("Dracula (picture character made from one picture with tools/paper_puppet.py)")
	var result: Variant = SpritePackLoader.load_pack("dracula", "res://characters/dracula")
	_check(result is SpriteCharacter, "Dracula loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var dracula: SpriteCharacter = result
	_check(dracula.load_now(true) and dracula.problem() == "", "every clip of Dracula decodes")
	_check(dracula.display_name == "Dracula" and is_equal_approx(dracula.preferred_height, 159.0) and dracula.clip_names().size() == 11,
		"name, height and eleven clips (two of them for fishing)")
	var dance_names := _dance_names(dracula)
	_check(dance_names == ["Cape Swish", "Bat Swarm", "Night Flight"], "dances in order: %s" % [dance_names])
	# Between the things he does he stands still, and a frame that stays is saved once.
	var idle := dracula.get_clip("idle").frames(true)
	_check(idle.frame_count() == 161 and is_equal_approx(idle.duration(), 8.0), "idle has 161 frames over 8 s")
	# The long dances are saved at fewer pixels, to keep their memory down, and drawn back up to full size.
	var flight := dracula.get_clip("dance_night_flight")
	_check(is_equal_approx(flight.seconds, 10.0) and absf(flight.frames(true).scale - 1.0 / 0.6) < 0.001,
		"Night Flight lasts 10 s and is drawn at 1/0.6 of its saved size")
	var swarm := dracula.get_clip("dance_bat_swarm")
	_check(is_equal_approx(swarm.seconds, 4.0) and absf(swarm.frames(true).scale - 1.0 / 0.7) < 0.001,
		"Bat Swarm lasts 4 s and is drawn at 1/0.7 of its saved size")
	_check(not dracula.has_clip("action_bat_swarm") and dracula.has_clip("dance_bat_swarm"), "Bat Swarm is a dance")
	_check(_unshrunk(dracula), "no clip of Dracula is shrunk on loading")
	_check(_thirty_a_second(dracula), "every clip of Dracula is drawn at 30 frames a second")
	_check(_plays_unevenly(dracula, 30) == [] and _plays_unevenly(dracula, 60) == [],
		"at 30 and at 60 frames a second the app shows every picture of every clip, each for its own time: %s %s"
		% [_plays_unevenly(dracula, 30), _plays_unevenly(dracula, 60)])
	_check(_no_stray_pictures("res://characters/dracula") == [], "no picture is left in Dracula's folder that his character.json does not use: %s"
		% [_no_stray_pictures("res://characters/dracula")])
	# His walk ends with its first frame once more, for the app's sake; an export leaves that out.
	var walk := dracula.get_clip("walk").frames(true)
	var exported: Variant = FrameExporter.clip_frames("res://characters/dracula", "walk")
	var seconds := 0.0
	if exported is FrameExporter.Clip:
		for d in (exported as FrameExporter.Clip).durations:
			seconds += d
	_check(walk.frame_count() == 19 and exported is FrameExporter.Clip and (exported as FrameExporter.Clip).frames.size() == 18
			and absf(seconds - 0.6) < 0.0005 and absf((exported as FrameExporter.Clip).durations[0] - 1.0 / 30.0) < 0.001,
		"his walk is 18 pictures and the first once more; exported, it is the 18, a thirtieth of a second each")
	dracula.close()


## True if every clip of [param character] changes frame thirty times a second: every change
## comes half a screen refresh (1/120 s) before a whole number of thirtieths of a second, which
## is how tools/paper_puppet.py times them (see timings() there), no frame is shown for less
## than about a thirtieth, and a frame shown for longer holds still for a whole number of
## them. A looping clip may end with its first frame once more, for the last 1/120 s.
func _thirty_a_second(character: SpriteCharacter) -> bool:
	for key: String in character.clip_names():
		var clip := character.get_clip(key).frames(true)
		if clip == null:
			return false
		var count := clip.ends.size()
		var before := 0.0
		for i in range(count):
			var end := clip.ends[i]
			var ends_the_clip := i == count - 1
			var ticks := (end + (0.0 if ends_the_clip else 1.0 / 120.0)) * 30.0
			if absf(ticks - roundf(ticks)) > 0.05:
				return false
			if end - before < (0.004 if ends_the_clip else 0.024):
				return false
			before = end
	return true


## Plays every clip of [param character] the way the app does when it draws [param fps] times a
## second, for four runs of the clip: the clip's time is the sum of the times between the app's
## frames (which are never exactly 1/fps), and the frame shown is the first that ends after
## it, as [method SpriteClip.frame_at] picks it. Returns the names of the clips in which a
## picture was skipped, or was shown for more or fewer of the app's frames than its time in
## the clip asks for. Smooth playing means an empty list.
## [br]A clip's last frame is the same picture as its first (see timings() in
## tools/paper_puppet.py), so the two count as one picture, held across the moment the clip
## starts again.
func _plays_unevenly(character: SpriteCharacter, fps: int) -> Array:
	var uneven := []
	for key: String in character.clip_names():
		var clip := character.get_clip(key).frames(true)
		if clip == null:
			uneven.append(key)
			continue
		var count := clip.frame_count()
		if count < 3:
			continue
		var images: Array = clip.get("_images")
		if not FrameExporter.same_picture(images[0], images[count - 1]):
			uneven.append(key + " (does not end on its first picture)")
			continue
		var length := clip.duration()
		var pictures := count - 1
		# How many thirtieths of a second each picture is shown for.
		var wanted := PackedInt32Array()
		wanted.append(roundi((clip.ends[0] + length - clip.ends[count - 2]) * 30.0))
		for i in range(1, pictures):
			wanted.append(roundi((clip.ends[i] - clip.ends[i - 1]) * 30.0))
		var time := 0.0
		var showing := 0
		var shown := 1
		var changes := 0
		var ok := true
		for step in range(1, int(4.0 * length * fps) + 1):
			time += 1.0 / fps + 0.0004 * sin(step * 12.9898)
			var frame := mini(clip.ends.bsearch(fmod(time, length), false), count - 1)
			var picture := frame % pictures
			if picture == showing:
				shown += 1
				continue
			# (The first showing began part of the way through its picture's time.)
			if (picture - showing + pictures) % pictures != 1 or (changes > 0 and shown * 30 != wanted[showing] * fps):
				ok = false
				break
			changes += 1
			showing = picture
			shown = 1
		if not ok:
			uneven.append(key)
	return uneven


## The picture files in the pack folder [param dir] that its character.json does not name:
## leftovers of an older look, which must not ship. (A pack's working files are in folders
## whose names start with "_", which are not looked into.)
func _no_stray_pictures(dir: String) -> Array:
	var manifest: Variant = SpritePackLoader.parse_json(FileAccess.get_file_as_string(dir.path_join("character.json")))
	var named := {}
	if manifest is Dictionary and (manifest as Dictionary).get("clips") is Dictionary:
		for clip: Variant in ((manifest as Dictionary)["clips"] as Dictionary).values():
			if clip is Dictionary:
				named[str((clip as Dictionary).get("file", ""))] = true
	var stray := []
	for file in SpritePackLoader.list_files(dir):
		if SpritePackLoader.is_image(file) and not named.has(file):
			stray.append(file)
	return stray


func _test_pebble() -> void:
	print("Pebble (a picture puppet made with tools/puppet_art.py)")
	var result: Variant = SpritePackLoader.load_pack("pebble", "res://characters/pebble")
	_check(result is SpriteCharacter, "Pebble loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var pebble: SpriteCharacter = result
	_check(pebble.load_now(true) and pebble.problem() == "", "every clip of Pebble decodes")
	_check(pebble.display_name == "Pebble" and is_equal_approx(pebble.preferred_height, 158.0) and pebble.clip_names().size() == 12,
		"name, height and twelve clips (two of them for fishing)")
	var dance_names := _dance_names(pebble)
	_check(dance_names == ["Flipper Flap", "Belly Slide", "Fish Snack", "Snow Day"], "dances in order: %s" % [dance_names])
	var idle := pebble.get_clip("idle").frames(true)
	_check(idle.frame_count() == 80 and is_equal_approx(idle.duration(), 8.0), "idle has 80 frames over 8 s")
	# Its three dances are saved at fewer pixels and drawn back up to full size.
	var scales := {"dance_belly_slide": 0.75, "dance_fish_snack": 0.7, "dance_snow_day": 0.65}
	var full_size := true
	for key: String in scales:
		full_size = full_size and absf(pebble.get_clip(key).frames(true).scale - 1.0 / scales[key]) < 0.001
	_check(full_size, "its own dances are drawn at full size")
	_check(is_equal_approx(pebble.get_clip("dance_snow_day").seconds, 10.0) and is_equal_approx(pebble.get_clip("dance_belly_slide").seconds, 4.0),
		"Snow Day lasts 10 s and Belly Slide 4 s")
	_check(_unshrunk(pebble), "no clip of Pebble is shrunk on loading")
	pebble.close()


func _test_scarecrow() -> void:
	print("Scarecrow (picture character drawn with tools/chibi_art.py)")
	var result: Variant = SpritePackLoader.load_pack("scarecrow", "res://characters/scarecrow")
	_check(result is SpriteCharacter, "Scarecrow loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var scarecrow: SpriteCharacter = result
	_check(scarecrow.load_now(true) and scarecrow.problem() == "", "every clip of Scarecrow decodes")
	_check(scarecrow.display_name == "Scarecrow" and is_equal_approx(scarecrow.preferred_height, 197.0)
			and scarecrow.clip_names().size() == 12, "name, height and twelve clips")
	var dance_names := _dance_names(scarecrow)
	_check(dance_names == ["Hay Shake", "Harvest Moon", "Hoedown", "Straw Storm"], "dances in order: %s" % [dance_names])
	var idle := scarecrow.get_clip("idle").frames(true)
	_check(idle.frame_count() == 80 and is_equal_approx(idle.duration(), 8.0), "idle has 80 frames over 8 s")
	# His three dances are saved at fewer pixels and drawn back up to full size.
	var scales := {"dance_hoedown": 0.62, "dance_straw_storm": 0.62, "dance_harvest_moon": 0.58}
	var full_size := true
	for key: String in scales:
		full_size = full_size and absf(scarecrow.get_clip(key).frames(true).scale - 1.0 / scales[key]) < 0.001
	_check(full_size, "his own dances are drawn at full size")
	_check(is_equal_approx(scarecrow.get_clip("dance_harvest_moon").seconds, 10.0)
			and is_equal_approx(scarecrow.get_clip("dance_hoedown").seconds, 4.0), "Harvest Moon lasts 10 s and Hoedown 4 s")
	_check(_unshrunk(scarecrow), "no clip of Scarecrow is shrunk on loading")
	scarecrow.close()


func _test_jester() -> void:
	print("Jester (picture character drawn with tools/chibi_art.py)")
	var result: Variant = SpritePackLoader.load_pack("jester", "res://characters/jester")
	_check(result is SpriteCharacter, "Jester loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var jester: SpriteCharacter = result
	_check(jester.load_now(true) and jester.problem() == "", "every clip of Jester decodes")
	_check(jester.display_name == "Jester" and is_equal_approx(jester.preferred_height, 208.0) and jester.clip_names().size() == 12,
		"name, height and twelve clips (two of them for fishing)")
	var dance_names := _dance_names(jester)
	_check(dance_names == ["Jingle Jig", "Banana Slip", "Cartwheels", "Juggling Act"], "dances in order: %s" % [dance_names])
	var idle := jester.get_clip("idle").frames(true)
	_check(idle.frame_count() == 80 and is_equal_approx(idle.duration(), 8.0), "idle has 80 frames over 8 s")
	# His three dances are saved at fewer pixels and drawn back up to full size.
	var scales := {"dance_juggling_act": 0.65, "dance_cartwheels": 0.62, "dance_banana_slip": 0.58}
	var full_size := true
	for key: String in scales:
		full_size = full_size and absf(jester.get_clip(key).frames(true).scale - 1.0 / scales[key]) < 0.001
	_check(full_size, "his own dances are drawn at full size")
	_check(is_equal_approx(jester.get_clip("dance_banana_slip").seconds, 10.0) and is_equal_approx(jester.get_clip("dance_cartwheels").seconds, 4.0),
		"Banana Slip lasts 10 s and Cartwheels 4 s")
	_check(_unshrunk(jester), "no clip of Jester is shrunk on loading")
	jester.close()


func _test_frankie() -> void:
	print("Frankie (picture character drawn with tools/chibi_art.py)")
	var result: Variant = SpritePackLoader.load_pack("frankie", "res://characters/frankie")
	_check(result is SpriteCharacter, "Frankie loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var frankie: SpriteCharacter = result
	_check(frankie.load_now(true) and frankie.problem() == "", "every clip of Frankie decodes")
	_check(frankie.display_name == "Frankie" and is_equal_approx(frankie.preferred_height, 181.0) and frankie.clip_names().size() == 12,
		"name, height and twelve clips (two of them for fishing)")
	var dance_names := _dance_names(frankie)
	_check(dance_names == ["Monster Bop", "It's Alive!", "Lose His Head", "Monster Mash"], "dances in order: %s" % [dance_names])
	var idle := frankie.get_clip("idle").frames(true)
	_check(idle.frame_count() == 80 and is_equal_approx(idle.duration(), 8.0), "idle has 80 frames over 8 s")
	# His three dances are saved at fewer pixels and drawn back up to full size.
	var scales := {"dance_monster_mash": 0.7, "dance_its_alive": 0.62, "dance_lose_his_head": 0.62}
	var full_size := true
	for key: String in scales:
		full_size = full_size and absf(frankie.get_clip(key).frames(true).scale - 1.0 / scales[key]) < 0.001
	_check(full_size, "his own dances are drawn at full size")
	_check(is_equal_approx(frankie.get_clip("dance_its_alive").seconds, 4.0) and is_equal_approx(frankie.get_clip("dance_lose_his_head").seconds, 4.0),
		"It's Alive! and Lose His Head last 4 s each")
	_check(_unshrunk(frankie), "no clip of Frankie is shrunk on loading")
	frankie.close()


func _test_biscuit() -> void:
	print("Biscuit (a picture puppet made with tools/puppet_art.py, whose artwork faces left)")
	var result: Variant = SpritePackLoader.load_pack("biscuit", "res://characters/biscuit")
	_check(result is SpriteCharacter, "Biscuit loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var biscuit: SpriteCharacter = result
	_check(biscuit.load_now(true) and biscuit.problem() == "", "every clip of Biscuit decodes")
	_check(biscuit.display_name == "Biscuit" and is_equal_approx(biscuit.preferred_height, 140.0) and biscuit.clip_names().size() == 12,
		"name, height and twelve clips (two of them for fishing)")
	# Its picture looks to the left, so the app has to mirror it when it walks to the right.
	_check(biscuit.natural_facing == -1, "its artwork faces left")
	var dance_names := _dance_names(biscuit)
	_check(dance_names == ["Tippy Taps", "Biscuit Time", "Good Dog!", "Zoomies"], "dances in order: %s" % [dance_names])
	var idle := biscuit.get_clip("idle").frames(true)
	_check(idle.frame_count() == 80 and is_equal_approx(idle.duration(), 8.0), "idle has 80 frames over 8 s")
	# Its three dances are saved at fewer pixels and drawn back up to full size.
	var scales := {"dance_zoomies": 0.75, "dance_biscuit_time": 0.75, "dance_good_dog": 0.7}
	var full_size := true
	for key: String in scales:
		full_size = full_size and absf(biscuit.get_clip(key).frames(true).scale - 1.0 / scales[key]) < 0.001
	_check(full_size, "its own dances are drawn at full size")
	_check(is_equal_approx(biscuit.get_clip("dance_good_dog").seconds, 8.0) and is_equal_approx(biscuit.get_clip("dance_zoomies").seconds, 4.0),
		"Good Dog! lasts 8 s and Zoomies 4 s")
	for key in ["walk", "sit", "sleep", "drag", "fall"]:
		if not biscuit.has_clip(key):
			_check(false, "Biscuit has a %s clip" % key)
	_check(_unshrunk(biscuit), "no clip of Biscuit is shrunk on loading")
	biscuit.close()


func _test_mochi() -> void:
	print("Mochi (a picture puppet made with tools/puppet_art.py, with a tail and paws held up that its picture does not have)")
	var result: Variant = SpritePackLoader.load_pack("mochi", "res://characters/mochi")
	_check(result is SpriteCharacter, "Mochi loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var mochi: SpriteCharacter = result
	_check(mochi.load_now(true) and mochi.problem() == "", "every clip of Mochi decodes")
	_check(mochi.display_name == "Mochi" and is_equal_approx(mochi.preferred_height, 143.0) and mochi.clip_names().size() == 12,
		"name, height and twelve clips (two of them for fishing)")
	# It faces us in its picture; its pack says right, as the other buddies' do.
	_check(mochi.natural_facing == 1, "its artwork counts as facing right")
	var dance_names := _dance_names(mochi)
	_check(dance_names == ["Paws Up", "Lucky Cat", "Meow Song", "Yarn Ball"], "dances in order: %s" % [dance_names])
	var idle := mochi.get_clip("idle").frames(true)
	_check(idle.frame_count() == 80 and is_equal_approx(idle.duration(), 8.0), "idle has 80 frames over 8 s")
	# Its three dances are saved at fewer pixels and drawn back up to full size.
	var scales := {"dance_lucky_cat": 0.75, "dance_yarn_ball": 0.7, "dance_meow_song": 0.75}
	var full_size := true
	for key: String in scales:
		full_size = full_size and absf(mochi.get_clip(key).frames(true).scale - 1.0 / scales[key]) < 0.001
	_check(full_size, "its own dances are drawn at full size")
	_check(is_equal_approx(mochi.get_clip("dance_yarn_ball").seconds, 6.0) and is_equal_approx(mochi.get_clip("dance_lucky_cat").seconds, 4.0)
		and is_equal_approx(mochi.get_clip("dance_meow_song").seconds, 4.0), "Yarn Ball lasts 6 s, Lucky Cat and Meow Song 4 s")
	for key in ["walk", "sit", "sleep", "drag", "fall"]:
		if not mochi.has_clip(key):
			_check(false, "Mochi has a %s clip" % key)
	_check(_unshrunk(mochi), "no clip of Mochi is shrunk on loading")
	_check(BreakReminders.message_for("mochi") == Labels.text("break.message_mochi")
		and BreakReminders.message_for("mochi") != Labels.text("break.message"), "Mochi has a break reminder of its own")
	# A treat is held at its mouth, the "w" under its nose in its picture.
	_check(mochi.mouth.is_equal_approx(Vector2(0.0, 0.57)), "a treat is held at its mouth: %s" % mochi.mouth)
	mochi.close()


func _test_twiga() -> void:
	print("Twiga (a picture puppet made with tools/puppet_art.py)")
	var result: Variant = SpritePackLoader.load_pack("twiga", "res://characters/twiga")
	_check(result is SpriteCharacter, "Twiga loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var twiga: SpriteCharacter = result
	_check(twiga.load_now(true) and twiga.problem() == "", "every clip of Twiga decodes")
	_check(twiga.display_name == "Twiga" and is_equal_approx(twiga.preferred_height, 152.0) and twiga.clip_names().size() == 15,
		"name, height and fifteen clips (five of them for fishing, three of those for putting her twig away)")
	# Her picture looks to the right, so the app mirrors her when she walks to the left.
	_check(twiga.natural_facing == 1, "her artwork faces right")
	var dance_names := _dance_names(twiga)
	_check(dance_names == ["Happy Hooves", "Leaf Twirl", "Neck Sway", "Treetop Snack"], "dances in order: %s" % [dance_names])
	var idle := twiga.get_clip("idle").frames(true)
	_check(idle.frame_count() == 80 and is_equal_approx(idle.duration(), 8.0), "idle has 80 frames over 8 s")
	var sit := twiga.get_clip("sit").frames(true)
	_check(sit.frame_count() == 72 and is_equal_approx(sit.duration(), 6.0), "resting (the sit clip) has 72 frames over 6 s")
	# Her three dances are saved at fewer pixels and drawn back up to full size.
	var scales := {"dance_leaf_twirl": 0.75, "dance_neck_sway": 0.75, "dance_treetop_snack": 0.75}
	var full_size := true
	for key: String in scales:
		full_size = full_size and absf(twiga.get_clip(key).frames(true).scale - 1.0 / scales[key]) < 0.001
	_check(full_size, "her own dances are drawn at full size")
	var four_seconds := true
	for key: String in scales:
		four_seconds = four_seconds and is_equal_approx(twiga.get_clip(key).seconds, 4.0)
	_check(four_seconds and is_equal_approx(twiga.get_clip("dance").seconds, 1.0), "her own dances last 4 s each, and Happy Hooves 1 s")
	for key in ["walk", "sit", "sleep", "drag", "fall"]:
		if not twiga.has_clip(key):
			_check(false, "Twiga has a %s clip" % key)
	_check(_unshrunk(twiga), "no clip of Twiga is shrunk on loading")
	twiga.close()


func _test_kibo() -> void:
	print("Kibo (a picture puppet made with tools/puppet_art.py, who faces us)")
	var result: Variant = SpritePackLoader.load_pack("kibo", "res://characters/kibo")
	_check(result is SpriteCharacter, "Kibo loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var kibo: SpriteCharacter = result
	_check(kibo.load_now(true) and kibo.problem() == "", "every clip of Kibo decodes")
	_check(kibo.display_name == "Kibo" and is_equal_approx(kibo.preferred_height, 146.0) and kibo.clip_names().size() == 12,
		"name, height and twelve clips (two of them for fishing)")
	# He faces us and walks sideways to the right, so the app mirrors him when he walks to the left.
	_check(kibo.natural_facing == 1, "his artwork faces right")
	var dance_names := _dance_names(kibo)
	_check(dance_names == ["Happy Claps", "Chest Drum", "Jungle Shuffle", "Vine Swing"], "dances in order: %s" % [dance_names])
	var idle := kibo.get_clip("idle").frames(true)
	_check(idle.frame_count() == 80 and is_equal_approx(idle.duration(), 8.0), "idle has 80 frames over 8 s")
	# His three dances are saved at fewer pixels and drawn back up to full size.
	var scales := {"dance_chest_drum": 0.75, "dance_jungle_shuffle": 0.75, "dance_vine_swing": 0.7}
	var full_size := true
	for key: String in scales:
		full_size = full_size and absf(kibo.get_clip(key).frames(true).scale - 1.0 / scales[key]) < 0.001
	_check(full_size, "his own dances are drawn at full size")
	var vine := kibo.get_clip("dance_vine_swing").frames(true)
	_check(vine.frame_count() == 120 and is_equal_approx(vine.duration(), 8.0), "Vine Swing has 120 frames over 8 s")
	_check(is_equal_approx(kibo.get_clip("dance_vine_swing").seconds, 8.0) and is_equal_approx(kibo.get_clip("dance_chest_drum").seconds, 4.0)
			and is_equal_approx(kibo.get_clip("dance_jungle_shuffle").seconds, 4.0),
		"Vine Swing lasts 8 s, and Chest Drum and Jungle Shuffle 4 s each")
	for key in ["walk", "sit", "sleep", "drag", "fall"]:
		if not kibo.has_clip(key):
			_check(false, "Kibo has a %s clip" % key)
	_check(_unshrunk(kibo), "no clip of Kibo is shrunk on loading")
	kibo.close()


func _test_hana() -> void:
	print("Hana (a picture puppet made with tools/puppet_art.py, the buddy a new mate starts as)")
	var result: Variant = SpritePackLoader.load_pack("hana", "res://characters/hana")
	_check(result is SpriteCharacter, "Hana loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var hana: SpriteCharacter = result
	_check(hana.load_now(true) and hana.problem() == "", "every clip of Hana decodes")
	_check(hana.display_name == "Hana" and is_equal_approx(hana.preferred_height, 163.0) and hana.clip_names().size() == 12,
		"name, height and twelve clips (two of them for fishing)")
	# Her picture looks to the left, so the app mirrors her when she walks to the right.
	_check(hana.natural_facing == -1, "her artwork faces left")
	_check(CharacterLibrary.DEFAULT_ID == "hana" and BuddyConfig.new().default_character == "hana",
		"she is the buddy a new mate starts as")
	var dance_names := _dance_names(hana)
	_check(dance_names == ["Peace Sign", "Blown Kiss", "Happy Hop", "Twirl"], "dances in order: %s" % [dance_names])
	var idle := hana.get_clip("idle").frames(true)
	_check(idle.frame_count() == 60 and is_equal_approx(idle.duration(), 6.0), "idle has 60 frames over 6 s")
	var sit := hana.get_clip("sit").frames(true)
	_check(sit.frame_count() == 80 and is_equal_approx(sit.duration(), 8.0), "sitting has 80 frames over 8 s")
	# Her three dances are saved at fewer pixels and drawn back up to full size.
	var scales := {"dance_twirl": 0.75, "dance_blown_kiss": 0.75, "dance_happy_hop": 0.75}
	var full_size := true
	for key: String in scales:
		full_size = full_size and absf(hana.get_clip(key).frames(true).scale - 1.0 / scales[key]) < 0.001
	_check(full_size, "her own dances are drawn at full size")
	_check(is_equal_approx(hana.get_clip("dance_twirl").seconds, 4.0) and is_equal_approx(hana.get_clip("dance_blown_kiss").seconds, 4.0)
			and is_equal_approx(hana.get_clip("dance_happy_hop").seconds, 2.0) and is_equal_approx(hana.get_clip("dance").seconds, 1.0),
		"Twirl and Blown Kiss last 4 s each, Happy Hop 2 s and Peace Sign 1 s")
	for key in ["walk", "sit", "sleep", "drag", "fall"]:
		if not hana.has_clip(key):
			_check(false, "Hana has a %s clip" % key)
	_check(_unshrunk(hana), "no clip of Hana is shrunk on loading")
	# A treat is held at her open mouth, under her nose (the usual spot would put it on her nose).
	_check(hana.mouth.is_equal_approx(Vector2(0.0, 0.45)), "a treat is held at her mouth: %s" % hana.mouth)
	hana.close()


## The names of [param character]'s dances, in the order the app lists them.
func _dance_names(character: SpriteCharacter) -> Array:
	var names := []
	for clip in character.dance_clips:
		names.append(clip.display_name)
	return names


## True if none of [param character]'s clips had to be made smaller when it was loaded, so
## they are all as sharp as they were drawn.
func _unshrunk(character: SpriteCharacter) -> bool:
	for key: String in character.clip_names():
		var clip := character.get_clip(key).frames(true)
		if clip == null or not is_equal_approx(clip.shrink, 1.0):
			return false
	return true


func _test_ember() -> void:
	print("Ember (picture character with WebP sprite sheets)")
	var result: Variant = SpritePackLoader.load_pack("ember", "res://characters/ember")
	_check(result is SpriteCharacter, "Ember loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var ember: SpriteCharacter = result
	_check(ember.load_now(true) and ember.problem() == "", "every clip of Ember decodes")
	_check(ember.display_name == "Ember" and is_equal_approx(ember.preferred_height, 163.0), "name and height")
	_check(ember.clip_names().size() == 12, "twelve clips (two of them for fishing)")
	var dance_names := _dance_names(ember)
	_check(dance_names == ["Happy Flames", "Fireworks", "Flare Up", "Hot Potato"], "dances in order: %s" % [dance_names])
	var idle := ember.get_clip("idle").frames(true)
	_check(idle.frame_count() == 60 and is_equal_approx(idle.duration(), 6.0), "idle has 60 frames over 6 s")
	# The sheet's cells are 267 x 432 with two empty pixels all round. The outside of Ember's
	# glow is very faint: it does not count as the drawing, but it must not be cut off either.
	_check(idle.frame_size == Vector2i(265, 430) and idle.content_width < 255.0,
		"the faint edge of the glow is kept: frames of %s, the drawing %d wide" % [idle.frame_size, idle.content_width])
	_check(is_equal_approx(ember.get_clip("dance_fireworks").seconds, 2.0), "Fireworks lasts two seconds")
	ember.close()


func _test_lightbulb() -> void:
	print("Lightbulb (picture character drawn by its own script, like Ember)")
	var result: Variant = SpritePackLoader.load_pack("lightbulb", "res://characters/lightbulb")
	_check(result is SpriteCharacter, "Lightbulb loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var bulb: SpriteCharacter = result
	_check(bulb.load_now(true) and bulb.problem() == "", "every clip of Lightbulb decodes")
	_check(bulb.display_name == "Lightbulb" and is_equal_approx(bulb.preferred_height, 162.0) and bulb.clip_names().size() == 12,
		"name, height and twelve clips (two of them for fishing)")
	var dance_names := _dance_names(bulb)
	_check(dance_names == ["Glow Bop", "Bright Idea", "Disco Glow", "Flicker"], "dances in order: %s" % [dance_names])
	var idle := bulb.get_clip("idle").frames(true)
	_check(idle.frame_count() == 60 and is_equal_approx(idle.duration(), 6.0), "idle has 60 frames over 6 s")
	# Its three dances and its fishing clips are saved at fewer pixels and drawn back up to full size.
	var scales := {"dance_bright_idea": 0.9, "dance_flicker": 0.9, "dance_disco_glow": 0.8, "fish_hold": 0.75, "fish_reel": 0.75}
	var full_size := true
	for key: String in scales:
		full_size = full_size and absf(bulb.get_clip(key).frames(true).scale - 1.0 / scales[key]) < 0.001
	_check(full_size, "its own dances and its fishing clips are drawn at full size")
	_check(is_equal_approx(bulb.get_clip("dance_disco_glow").seconds, 4.0) and is_equal_approx(bulb.get_clip("dance_bright_idea").seconds, 2.0),
		"Disco Glow lasts 4 s and Bright Idea 2 s")
	_check(is_equal_approx(bulb.get_clip("fish_hold").seconds, 4.0) and is_equal_approx(bulb.get_clip("fish_reel").seconds, 0.8),
		"it waits for a bite in a 4-second loop, and reels in two tugs to each 0.8 seconds")
	_check(_unshrunk(bulb), "no clip of Lightbulb is shrunk on loading")
	_check(bulb.mouth.is_equal_approx(Vector2(0.0, 0.48)), "a treat is held at its mouth: %s" % bulb.mouth)
	# Holding the rod: the hand is out to the right of its base, at the same height while it waits
	# and a little higher while it reels in.
	var frame := CharacterFrame.new()
	frame.clip = "fish_hold"
	var hold := bulb.grip(frame)
	frame.clip = "fish_reel"
	var reel := bulb.grip(frame)
	_check(hold.is_finite() and reel.is_finite() and hold.x > 0.15 and hold.y < -0.25 and hold.y > -0.35 and reel.y < hold.y,
		"it holds the rod in its right hand, beside its base (%s waiting, %s reeling in)" % [hold, reel])
	_check(BreakReminders.message_for("lightbulb") == Labels.text("break.message_lightbulb")
		and BreakReminders.message_for("lightbulb") != Labels.text("break.message"), "Lightbulb has a break reminder of its own")
	bulb.close()


## Lark the bard and Rowan the swordsman: each made from one picture, cut into parts and
## animated by characters/<id>/_source/make_frames.py with tools/puppet_art.py, and saved as WebP
## sprite sheets.
func _test_bard_and_swordsman() -> void:
	print("Lark and Rowan (picture puppets made with tools/puppet_art.py)")
	var expected := {
		"lark": ["Lark", 162.0, 15, ["Strum Along", "Ballad", "Grand Finale", "Jig"]],
		"rowan": ["Rowan", 168.0, 14, ["Sword Swing", "Knight's Salute", "Whirlwind"]],
	}
	for id: String in expected:
		var want: Array = expected[id]
		var result: Variant = SpritePackLoader.load_pack(id, "res://characters/" + id)
		_check(result is SpriteCharacter, "%s loads: %s" % [want[0], result if result is String else "yes"])
		if not result is SpriteCharacter:
			continue
		var buddy: SpriteCharacter = result
		_check(buddy.load_now(true) and buddy.problem() == "", "every clip of %s decodes" % want[0])
		_check(buddy.display_name == want[0] and is_equal_approx(buddy.preferred_height, want[1]), "%s: name and height" % want[0])
		_check(buddy.clip_names().size() == want[2], "%s: %d clips" % [want[0], want[2]])
		var dance_names := []
		for clip in buddy.dance_clips:
			dance_names.append(clip.display_name)
		_check(dance_names == want[3], "%s's dances in order: %s" % [want[0], dance_names])
		var idle := buddy.get_clip("idle").frames(true)
		_check(idle.frame_count() == 60 and is_equal_approx(idle.duration(), 6.0), "%s's idle has 60 frames over 6 s" % want[0])
		for key in ["walk", "sit", "sleep", "drag", "fall"]:
			if not buddy.has_clip(key):
				_check(false, "%s has a %s clip" % [want[0], key])
		buddy.close()


func _test_image_template() -> void:
	print("Picture template")
	var result: Variant = SpritePackLoader.load_pack("template", "res://characters/_templates/image_pack")
	_check(result is SpriteCharacter, "the template loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var pack: SpriteCharacter = result
	_check(pack.load_now(true) and pack.problem() == "", "every clip of the template decodes")
	_check(pack.get_clip("idle").frames(true).frame_count() == 12, "idle comes from a folder of 12 frames")
	_check(pack.get_clip("dance_groove").frames(true).frame_count() == 16, "an 8x2 sheet has 16 frames")
	_check(pack.has_clip("sit") and pack.has_clip("drag"), "single pictures are found by name")
	pack.close()


func _test_sprite_maps() -> void:
	print("Sprite maps")
	var dir := "res://characters/_templates/image_pack"
	var options := SpritePackLoader.PackOptions.new()
	# Four frames out of the middle of an 8x2 sheet.
	var src := SpritePackLoader.ClipSource.new()
	src.key = "dance_part"
	src.file = "dance_groove_8x2.png"
	src.columns = 8
	src.rows = 2
	src.start = 6
	src.count = 4
	_check(SpritePackLoader.count_frames(dir, src, options) == 4, "a clip can use part of a sheet")
	var frames: Variant = SpritePackLoader.read_frames(dir, src, options, 4)
	_check(frames is Array and (frames as Array).size() == 4 and (frames[0] as Image).get_width() == 300,
		"its frames are cut from the right cells")
	src.count = 0
	_check(SpritePackLoader.count_frames(dir, src, options) == 10, "count 0 means every cell from the start on")
	src.start = 99
	_check(SpritePackLoader.count_frames(dir, src, options) is String, "a start past the end is reported")
	# Frames given as rectangles.
	src.start = 0
	src.rects.append(Rect2i(0, 0, 300, 330))
	src.rects.append(Rect2i(300, 330, 300, 330))
	_check(SpritePackLoader.count_frames(dir, src, options) == 2, "frames can be given as rectangles")
	var entry := src.to_manifest()
	_check(entry["file"] == "dance_groove_8x2.png" and (entry["frames"] as Array).size() == 2 and not entry.has("columns"),
		"a clip is written back to character.json")
	src.rects.append(Rect2i(2300, 0, 300, 330))
	_check(SpritePackLoader.read_frames(dir, src, options, 3) is String, "a rectangle outside the picture is reported")
	var described: Variant = SpritePackLoader.describe_pack(dir)
	_check(described is Dictionary and (described["sources"] as Dictionary).has("walk"), "a pack can be described without loading it")


func _test_clip_check() -> void:
	print("Opening a pack checks every clip, so a damaged one is reported straight away")
	var dir := "user://_test_clip_check"
	DirAccess.make_dir_recursive_absolute(dir)
	var idle := Image.create(40, 60, false, Image.FORMAT_RGBA8)
	idle.fill_rect(Rect2i(10, 10, 20, 40), Color.RED)
	idle.save_png(dir.path_join("idle.png"))
	idle.save_png(dir.path_join("walk.png"))
	var damaged := FileAccess.open(dir.path_join("dance_wiggle.png"), FileAccess.WRITE)
	damaged.store_buffer("this is not a picture".to_utf8_buffer())
	damaged.close()
	print("  (Godot prints errors about 'dance_wiggle.png' next: that damaged picture is on purpose.)")
	var result: Variant = SpritePackLoader.load_pack("check", dir)
	_check(result is SpriteCharacter, "a pack with one damaged clip still opens")
	if result is SpriteCharacter:
		var pack: SpriteCharacter = result
		pack.check_clips()
		var waited := 0
		while not pack.is_checked() and waited < 10000:
			OS.delay_msec(10)
			waited += 10
		_check(pack.problem().contains("dance_wiggle") and pack.get_clip("walk").failure() == "",
			"the damaged clip is reported, and only that one: %s" % pack.problem())
		pack.close()
	for file in ["idle.png", "walk.png", "dance_wiggle.png"]:
		DirAccess.remove_absolute(dir.path_join(file))
	DirAccess.remove_absolute(dir)


func _test_background_work() -> void:
	print("Background work stops as the app quits, so Godot can always shut down")
	# Godot runs one low-priority task at a time here and queues the rest: the case that
	# once kept the app from ever exiting (see BackgroundWork).
	var done: Array[int] = []
	var lock := Mutex.new()
	var work := func(i: int) -> void:
		OS.delay_msec(60)
		lock.lock()
		done.append(i)
		lock.unlock()
	var started := Time.get_ticks_msec()
	var ids: Array[int] = []
	for i in range(3):
		ids.append(BackgroundWork.post(work.bind(i), "test %d" % i))
	_check(BackgroundWork.running() == 3, "three pieces of work are under way: %d" % BackgroundWork.running())
	_check(BackgroundWork.stop(), "stopping waits until they have all finished")
	_check(done.size() == 3 and BackgroundWork.running() == 0, "all three ran to the end: %s" % [done])
	_check(Time.get_ticks_msec() - started >= 60, "(and it did wait for them)")
	for id in ids:
		WorkerThreadPool.wait_for_task_completion(id)  # (Godot needs every task waited for once)
	var refused := BackgroundWork.post(func() -> void: done.append(99), "too late")
	OS.delay_msec(50)
	_check(refused == -1 and not done.has(99) and BackgroundWork.running() == 0,
		"once stopped, nothing new starts")

	# A buddy whose animations are wanted after that: nothing is decoded, nothing goes wrong.
	var dir := "user://_test_background_work"
	DirAccess.make_dir_recursive_absolute(dir)
	var picture := Image.create(40, 60, false, Image.FORMAT_RGBA8)
	picture.fill_rect(Rect2i(10, 10, 20, 40), Color.BLUE)
	for file in ["idle.png", "walk.png", "sit.png"]:
		picture.save_png(dir.path_join(file))
	var result: Variant = SpritePackLoader.load_pack("work", dir)
	_check(result is SpriteCharacter, "a buddy still opens while background work is stopped")
	if result is SpriteCharacter:
		var pack: SpriteCharacter = result
		pack.check_clips()
		pack.prepare("walk")
		_check(pack.get_clip("walk").frames() == null and pack.get_clip("walk").failure() == ""
				and BackgroundWork.running() == 0,
			"its other animations are not decoded, and are not marked as broken either")
		var jobs := BackgroundJobs.new()
		var job_ran := [false]
		jobs.run(func() -> bool: return true, func(_r: Variant) -> void: job_ran[0] = true)
		_check(not jobs.busy() and not job_ran[0], "and no job starts")
		jobs.free()

		BackgroundWork.restart()
		pack.prepare("walk")
		var waited := 0
		while pack.get_clip("walk").frames() == null and waited < 5000:
			OS.delay_msec(10)
			waited += 10
		_check(pack.get_clip("walk").in_memory(), "once work may start again, the animation is decoded")

		# A closed buddy decodes nothing more, even if something still asks it to.
		pack.close()
		pack.prepare("sit")
		var sit := pack.get_clip("sit").frames()
		var idle := pack.get_clip("idle").frames(true)
		_check(sit == null and idle == null and pack.bytes_in_memory() == 0 and BackgroundWork.running() == 0,
			"once closed, a buddy decodes nothing more, even when its animations are asked for")
	BackgroundWork.restart()

	# The library lets go of the buddies it closes, so one asked for again is read afresh.
	var library := CharacterLibrary.new()
	library.scan()
	var before := library.load_character("pebble")
	library.close_all()
	var again := library.load_character("pebble") as SpriteCharacter
	_check(again != before and again != null and again.bytes_in_memory() > 0,
		"a buddy asked for after the library closed them all is read afresh, not handed back closed")
	library.close_all()
	for file in ["idle.png", "walk.png", "sit.png"]:
		DirAccess.remove_absolute(dir.path_join(file))
	DirAccess.remove_absolute(dir)


## A buddy let go of while its animations are decoded or its clips checked in the background, with
## the pool's threads for such work kept busy so that it is still queued: letting go never waits,
## the work never finds the buddy gone (once "SCRIPT ERROR: Attempt to call function
## 'null::_run_decode (Callable)' on a null instance"), and nothing is left running or un-waited.
func _test_letting_go_mid_work() -> void:
	print("Background work for a buddy let go of while it is queued or under way")
	var dir := "user://_test_letting_go"
	DirAccess.make_dir_recursive_absolute(dir)
	var picture := Image.create(40, 60, false, Image.FORMAT_RGBA8)
	picture.fill_rect(Rect2i(10, 10, 20, 40), Color.GREEN)
	for file in ["idle.png", "walk.png", "sit.png", "dance_wiggle.png"]:
		picture.save_png(dir.path_join(file))
	var errors := _script_errors.count
	var abandoned := BackgroundWork.abandoned()

	# Its animation waits to be decoded.
	var forgotten := BackgroundWork.forgotten()
	var busy := _keep_background_busy(300)
	var took := _let_go_mid_decode(dir)
	var handed_over := BackgroundWork.forgotten() > forgotten
	var finished := _background_work_done(busy, 5000)
	_check(took < 100 and handed_over,
		"a buddy let go of while an animation waits to be decoded is gone at once (%d ms), its task left for BackgroundWork to wait for" % took)
	_check(finished and _script_errors.count == errors and BackgroundWork.abandoned() == abandoned,
		"and once the work queued before it has run, nothing went wrong and nothing is running (%d running, %d script errors, %d abandoned)"
			% [BackgroundWork.running(), _script_errors.count - errors, BackgroundWork.abandoned() - abandoned])

	# Its clips wait to be checked.
	busy = _keep_background_busy(300)
	took = _let_go_mid_check(dir)
	finished = _background_work_done(busy, 5000)
	_check(took < 100 and finished and _script_errors.count == errors and BackgroundWork.abandoned() == abandoned,
		"the same for a buddy let go of while its clips wait to be checked (%d ms; %d running, %d script errors, %d abandoned)"
			% [took, BackgroundWork.running(), _script_errors.count - errors, BackgroundWork.abandoned() - abandoned])

	# Its clips are being checked: the check stops after the clip it is on.
	var gate := Semaphore.new()
	var started := Semaphore.new()
	var checked := [0]
	var lock := Mutex.new()
	var held_check := func() -> String:
		lock.lock()
		checked[0] += 1
		lock.unlock()
		started.post()
		_held_until(gate, 2000)
		return ""
	took = _let_go_while_checking(held_check, started)
	gate.post()
	finished = _background_work_done([], 5000)
	_check(took < 100 and finished and checked[0] == 1 and _script_errors.count == errors,
		"a buddy let go of while one of its clips is being checked is gone at once (%d ms), and the check stops after that clip (%d of 3 checked)"
			% [took, checked[0]])

	# Its animation is being decoded.
	gate = Semaphore.new()
	started = Semaphore.new()
	var held_decode := func() -> Variant:
		started.post()
		_held_until(gate, 2000)
		return "nothing decoded (on purpose)"
	took = _let_go_while_decoding(held_decode, started)
	gate.post()
	finished = _background_work_done([], 5000)
	_check(took < 100 and finished and _script_errors.count == errors,
		"an animation let go of while it is being decoded is gone at once, without waiting for it (%d ms)" % took)
	# Its task is done now, and is waited for by the next post(), or here by stop().
	forgotten = BackgroundWork.forgotten()
	_check(forgotten > 0 and BackgroundWork.stop() and BackgroundWork.forgotten() == 0,
		"and every task left to BackgroundWork is waited for once it is done (%d before stopping, %d after)"
			% [forgotten, BackgroundWork.forgotten()])
	BackgroundWork.restart()

	# Work whose object has gone all the same (not the app's own way of posting any more).
	busy = _keep_background_busy(100)
	print("  (BackgroundWork prints that a piece of work was not run next: its object is gone on purpose.)")
	var orphan := BackgroundWork.post(_work_of_something_gone(), "the work of something gone")
	WorkerThreadPool.wait_for_task_completion(orphan)
	finished = _background_work_done(busy, 5000)
	_check(finished and BackgroundWork.abandoned() == abandoned + 1 and _script_errors.count == errors,
		"work whose object has gone by the time a thread gets to it is not run, and is still counted as finished (%d running, %d abandoned, %d script errors)"
			% [BackgroundWork.running(), BackgroundWork.abandoned() - abandoned, _script_errors.count - errors])

	# Work whose call fails all the same, although it is valid: the script error stops only the
	# call, and the work still counts as finished, so stop() is not left waiting for it.
	var failing := Callable(OS, "delay_msec").bind(1, 2)  # (one argument too many)
	print("  (A SCRIPT ERROR about 'delay_msec' follows: a call that fails, on purpose.)")
	abandoned = BackgroundWork.abandoned()
	_script_errors.expect(1)
	var failed := BackgroundWork.post(failing, "a call that fails")
	WorkerThreadPool.wait_for_task_completion(failed)
	finished = _background_work_done([], 2000)
	var came := _script_errors.stop_expecting()
	var stopped := BackgroundWork.stop(2000)
	BackgroundWork.restart()
	_check(failing.is_valid() and finished and stopped and came == 1 and _script_errors.count == errors
			and BackgroundWork.abandoned() == abandoned,
		"valid work whose call fails is still counted as finished (%d running, stop() %s; %d script error from it, as expected, and %d others)"
			% [BackgroundWork.running(), stopped, came, _script_errors.count - errors])
	for file in ["idle.png", "walk.png", "sit.png", "dance_wiggle.png"]:
		DirAccess.remove_absolute(dir.path_join(file))
	DirAccess.remove_absolute(dir)


## Keeps the thread pool's threads for background work busy for [param ms] milliseconds (Godot
## runs only a few such tasks at once, and queues the rest behind them), and returns the tasks.
func _keep_background_busy(ms: int) -> Array[int]:
	var threads: int = ProjectSettings.get_setting("threading/worker_pool/max_threads", -1)
	if threads < 0:
		threads = OS.get_processor_count()
	var ratio: float = ProjectSettings.get_setting("threading/worker_pool/low_priority_thread_ratio", 0.3)
	var at_once := clampi(int(threads * ratio), 1, maxi(1, threads - 1))
	var busy: Array[int] = []
	for i in range(at_once):
		busy.append(BackgroundWork.post(Callable(OS, "delay_msec").bind(ms), "keeping a thread busy"))
	return busy


## Waits (at most [param ms] milliseconds) until no background work is running, then for the
## tasks in [param busy]. True if it all finished.
func _background_work_done(busy: Array[int], ms: int) -> bool:
	var give_up := Time.get_ticks_msec() + ms
	while BackgroundWork.running() > 0 and Time.get_ticks_msec() < give_up:
		OS.delay_msec(5)
	var done := BackgroundWork.running() == 0
	for task in busy:
		if done:
			WorkerThreadPool.wait_for_task_completion(task)
		else:
			BackgroundWork.forget(task)
	return done


## Waits on another thread until [param gate] is let through, or [param ms] milliseconds have
## gone by.
static func _held_until(gate: Semaphore, ms: int) -> void:
	var give_up := Time.get_ticks_msec() + ms
	while not gate.try_wait() and Time.get_ticks_msec() < give_up:
		OS.delay_msec(2)


## Opens the buddy in [param dir], asks for its walking animation (decoded in the background) and
## lets go of the buddy straight away. Returns how long letting go took, in milliseconds. (All in
## here, so that nothing of the caller's keeps the buddy.)
func _let_go_mid_decode(dir: String) -> int:
	var buddy: SpriteCharacter = SpritePackLoader.load_pack("letting-go", dir)
	buddy.prepare("walk")
	var started := Time.get_ticks_msec()
	buddy = null
	return Time.get_ticks_msec() - started


## Opens the buddy in [param dir], has it check its clips in the background, and lets go of it
## straight away. Returns how long letting go took, in milliseconds.
func _let_go_mid_check(dir: String) -> int:
	var buddy: SpriteCharacter = SpritePackLoader.load_pack("letting-go", dir)
	buddy.check_clips()
	var started := Time.get_ticks_msec()
	buddy = null
	return Time.get_ticks_msec() - started


## A buddy of three clips besides its idle one, each checked by [param check]; has it check them,
## waits until [param started] says the first check has begun, and lets go of the buddy. Returns
## how long letting go took, in milliseconds.
func _let_go_while_checking(check: Callable, started: Semaphore) -> int:
	var image := Image.create(4, 4, false, Image.FORMAT_RGBA8)
	var images: Array[Image] = [image]
	var idle := SpriteClip.create(images, Vector2i(4, 4))
	idle.ends = PackedFloat64Array([1.0])
	var never := func() -> Variant: return "not decoded (on purpose)"
	var clips := {"idle": LazyClip.new("idle", "", 1.0, "a test", never, idle)}
	for key in ["walk", "sit", "sleep"]:
		clips[key] = LazyClip.new(key, "", 1.0, "a test", never, null, true, check)
	var buddy: SpriteCharacter = SpriteCharacter.create("held", "Held", clips, 100.0, 1, false)
	buddy.check_clips()
	_held_until(started, 2000)
	var at := Time.get_ticks_msec()
	buddy = null
	return Time.get_ticks_msec() - at


## An animation decoded by [param decode]: asks for it, waits until [param started] says the
## decoding has begun, and lets go of it. Returns how long letting go took, in milliseconds.
func _let_go_while_decoding(decode: Callable, started: Semaphore) -> int:
	var clip := LazyClip.new("walk", "", 1.0, "a test", decode)
	clip.fetch()
	_held_until(started, 2000)
	var at := Time.get_ticks_msec()
	clip = null
	return Time.get_ticks_msec() - at


## Something with work to do, for [method _work_of_something_gone].
class Doomed:
	## Does nothing (it is never meant to run).
	func work() -> void:
		pass


## A [Callable] for the work of an object that is already gone.
func _work_of_something_gone() -> Callable:
	return Callable(Doomed.new(), "work")


## Buddies closed while their clips wait to be checked and their animations to be decoded, every
## piece of it slow, with the pool's threads for such work kept busy so that it is all still
## queued: all of it is called off before any of it is waited for, so none of it runs, and closing
## is over about as soon as the work queued before it is. (Each clip's decoding used to be called
## off only once the one before it had been waited for; by then Godot had already started it, as
## it starts the next task in the queue as soon as one ends, so every queued decode ran in full.)
## The same for the library closing several buddies, and for the app as it quits.
func _test_closing_mid_work() -> void:
	print("Closing buddies whose background work is queued")
	const BUSY_MS := 200  # the work queued before theirs
	const SLOW_MS := 500  # each check of a clip, and each decode
	var ran := [0]
	var lock := Mutex.new()
	var slow_decode := func() -> Variant:
		OS.delay_msec(SLOW_MS)
		lock.lock()
		ran[0] += 1
		lock.unlock()
		return "nothing decoded (on purpose)"
	var slow_check := func() -> String:
		OS.delay_msec(SLOW_MS)
		lock.lock()
		ran[0] += 1
		lock.unlock()
		return ""
	var errors := _script_errors.count

	var busy := _keep_background_busy(BUSY_MS)
	var buddy := _slow_busy_buddy("slow", slow_decode, slow_check)
	var started := Time.get_ticks_msec()
	buddy.close()
	var took := Time.get_ticks_msec() - started
	var finished := _background_work_done(busy, 5000)
	_check(took < SLOW_MS and ran[0] == 0 and finished,
		"a buddy closed while its clips wait to be checked and 4 animations to be decoded is closed in less than one decode's time (%d ms, each %d ms, the work before it %d ms), with none of that run (%d of 8 ran)"
			% [took, SLOW_MS, BUSY_MS, ran[0]])

	# The library calls off every buddy's work before it closes any of them. (Looking through the
	# folders takes scan() a moment of its own, which is not counted.)
	var library := CharacterLibrary.new()
	library.workshop = []
	started = Time.get_ticks_msec()
	library.scan()
	var looking := Time.get_ticks_msec() - started
	library.close_all()
	for way in ["close_all()", "scan()"]:
		ran[0] = 0
		busy = _keep_background_busy(BUSY_MS)
		for id in ["slow-a", "slow-b", "slow-c"]:
			library._loaded[id] = _slow_busy_buddy(id, slow_decode, slow_check)
		started = Time.get_ticks_msec()
		if way == "scan()":
			library.scan()
		else:
			library.close_all()
		took = Time.get_ticks_msec() - started - (looking if way == "scan()" else 0)
		finished = _background_work_done(busy, 10000)
		_check(took < SLOW_MS and ran[0] == 0 and finished and not library._loaded.has("slow-a"),
			"the same for three such buddies closed by the library's %s (%d ms, with none of their work run: %d of 24 ran)"
				% [way, took, ran[0]])
	library.close_all()

	# The app, as it quits, calls off its buddies' work before it waits for all background work.
	var app := BuddyDesktopApp.new()
	ran[0] = 0
	busy = _keep_background_busy(BUSY_MS)
	app.library._loaded["slow-q"] = _slow_busy_buddy("slow-q", slow_decode, slow_check)
	started = Time.get_ticks_msec()
	app._finish_background_work()
	took = Time.get_ticks_msec() - started
	BackgroundWork.restart()
	finished = _background_work_done(busy, 10000)
	_check(took < SLOW_MS and ran[0] == 0 and finished,
		"and the app, as it quits, does not wait for the work its buddies had queued (%d ms, %d of 8 ran)" % [took, ran[0]])
	app.free()
	_check(_script_errors.count == errors and BackgroundWork.running() == 0,
		"(and nothing went wrong: %d script errors, %d running)" % [_script_errors.count - errors, BackgroundWork.running()])


## A made-up buddy of four clips besides its idle one, each decoded by [param decode] and checked
## by [param check], with its check and the decoding of every clip set going.
func _slow_busy_buddy(id: String, decode: Callable, check: Callable) -> SpriteCharacter:
	var image := Image.create(4, 4, false, Image.FORMAT_RGBA8)
	var images: Array[Image] = [image]
	var idle := SpriteClip.create(images, Vector2i(4, 4))
	idle.ends = PackedFloat64Array([1.0])
	var never := func() -> Variant: return "not decoded (on purpose)"
	var clips := {"idle": LazyClip.new("idle", "", 1.0, "a test", never, idle)}
	var keys := ["walk", "sit", "sleep", "dance_slow"]
	for key: String in keys:
		clips[key] = LazyClip.new(key, "", 1.0, "a test", decode, null, true, check)
	var buddy: SpriteCharacter = SpriteCharacter.create(id, id, clips, 100.0, 1, false)
	buddy.check_clips()
	for key: String in keys:
		buddy.prepare(key)
	return buddy


func _test_painter() -> void:
	print("Painter (shapes for characters drawn in code: the same triangles as before it was sped up)")
	var rng := RandomNumberGenerator.new()
	rng.seed = 2024
	var shapes := 0
	var worst := 0.0
	var mismatch := ""
	for k in range(400):
		var c := Vector2(rng.randf_range(-300.0, 300.0), rng.randf_range(-300.0, 300.0))
		var a := Vector2(rng.randf_range(-200.0, 200.0), rng.randf_range(-200.0, 200.0))
		# Every few shapes, an awkward one: no length, no radius, sides of no length, mirrored.
		var b := a if k % 9 == 0 else a + Vector2(rng.randf_range(-80.0, 80.0), rng.randf_range(-80.0, 80.0))
		var radius := 0.0 if k % 11 == 0 else (0.005 if k % 13 == 0 else rng.randf_range(0.2, 40.0))
		var rx := rng.randf_range(0.3, 120.0) * (-1.0 if k % 7 == 0 else 1.0)
		var ry := rng.randf_range(0.3, 120.0)
		var w := rng.randf_range(1.0, 160.0)
		var h := rng.randf_range(1.0, 160.0)
		var r: float = [0.0, minf(w, h) / 2.0, rng.randf_range(0.0, 30.0), 0.4][k % 4]
		var pairs := [
			[Painter.ellipse_pixels(c, rx, ry), _old_ellipse(c, rx, ry)],
			[Painter.capsule_pixels(a, b, radius), _old_capsule(a, b, radius)],
			[Painter.round_rect_pixels(c, w, h, r), _old_round_rect(c, w, h, r)],
		]
		var colour := Color(rng.randf(), rng.randf(), rng.randf(), rng.randf())
		var width: float = [0.4, 1.0, rng.randf_range(0.5, 12.0)][k % 3]
		for pair in pairs:
			shapes += 1
			var now: PackedVector2Array = pair[0]
			var before: PackedVector2Array = pair[1]
			var meshes := [[Painter.fill_mesh(now, colour), _old_fill_mesh(before, colour)],
				[Painter.outline_mesh(now, colour, width), _old_outline_mesh(before, colour, width)]]
			if now.size() != before.size():
				mismatch = "shape %d has %d points, was %d" % [shapes, now.size(), before.size()]
				continue
			for i in range(now.size()):
				worst = maxf(worst, now[i].distance_to(before[i]))
			for m in meshes:
				var got: Array = m[0]
				var want: Array = m[1]
				if got.is_empty() != want.is_empty():
					mismatch = "shape %d: one mesh is empty" % shapes
					continue
				if got.is_empty():
					continue
				if got[0] != want[0] or got[2] != want[2]:
					mismatch = "shape %d: different triangles or colours" % shapes
				for i in range((got[1] as PackedVector2Array).size()):
					worst = maxf(worst, (got[1] as PackedVector2Array)[i].distance_to((want[1] as PackedVector2Array)[i]))
	_check(mismatch == "", "every shape has the same points, triangles and colours as before%s" % ("" if mismatch == "" else ": " + mismatch))
	_check(worst < 0.001, "and the same points to within a thousandth of a pixel (worst %.6f) across %d shapes" % [worst, shapes])


# The painter as it was, for the test above.
static func _old_ellipse(centre: Vector2, rx: float, ry: float) -> PackedVector2Array:
	var segments := clampi(int(maxf(absf(rx), absf(ry)) * 0.8), 12, 64)
	var points := PackedVector2Array()
	for i in range(segments):
		var a := TAU * i / float(segments)
		points.append(centre + Vector2(cos(a) * rx, sin(a) * ry))
	return points


static func _old_capsule(a: Vector2, b: Vector2, radius: float) -> PackedVector2Array:
	radius = absf(radius)
	var along := b - a
	var dir := along.normalized() if along.length() > 0.0001 else Vector2.RIGHT
	var normal := Vector2(-dir.y, dir.x)
	var start := normal.angle()
	var steps := clampi(int(radius * 0.8), 4, 16)
	var points := PackedVector2Array()
	for s in range(steps + 1):
		var t := start - PI * s / float(steps)
		points.append(b + Vector2(cos(t), sin(t)) * radius)
	for s in range(steps + 1):
		var t := start + PI - PI * s / float(steps)
		points.append(a + Vector2(cos(t), sin(t)) * radius)
	return _old_dedupe(points)


static func _old_round_rect(centre: Vector2, w: float, h: float, r: float) -> PackedVector2Array:
	w = absf(w)
	h = absf(h)
	r = clampf(r, 0.0, minf(w, h) / 2.0)
	var half := Vector2(w / 2.0, h / 2.0)
	var points := PackedVector2Array()
	var steps := clampi(int(r * 0.5), 2, 10)
	var corners := [centre + Vector2(half.x - r, half.y - r), centre + Vector2(-half.x + r, half.y - r),
		centre + Vector2(-half.x + r, -half.y + r), centre + Vector2(half.x - r, -half.y + r)]
	for c in range(4):
		var corner: Vector2 = corners[c]
		for s in range(steps + 1):
			var a := (c + s / float(steps)) * (PI / 2.0)
			points.append(corner + Vector2(cos(a), sin(a)) * r)
	return _old_dedupe(points)


static func _old_dedupe(points: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for pt in points:
		if out.is_empty() or out[out.size() - 1].distance_squared_to(pt) > 0.0001:
			out.append(pt)
	if out.size() > 1 and out[0].distance_squared_to(out[out.size() - 1]) <= 0.0001:
		out.remove_at(out.size() - 1)
	return out


static func _old_normals(points: PackedVector2Array) -> PackedVector2Array:
	var n := points.size()
	var area := 0.0
	for i in range(n):
		area += points[i].cross(points[(i + 1) % n])
	var side := 1.0 if area > 0.0 else -1.0
	var normals := PackedVector2Array()
	for i in range(n):
		var before := (points[i] - points[(i - 1 + n) % n]).normalized()
		var after := (points[(i + 1) % n] - points[i]).normalized()
		var n1 := Vector2(before.y, -before.x) * side
		var n2 := Vector2(after.y, -after.x) * side
		var normal := (n1 + n2).normalized()
		if normal == Vector2.ZERO:
			normal = n1 if n1 != Vector2.ZERO else Vector2.UP
		normals.append(normal / maxf(normal.dot(n1), 0.5))
	return normals


static func _old_fill_mesh(points: PackedVector2Array, color: Color) -> Array:
	var n := points.size()
	if n < 3:
		return []
	var centre := Vector2.ZERO
	for pt in points:
		centre += pt
	centre /= n
	var normals := _old_normals(points)
	var reach := 0.0
	for pt in points:
		reach = maxf(reach, centre.distance_to(pt))
	var half := minf(Painter.FEATHER * 0.5, reach * 0.25)
	var vertices := PackedVector2Array([centre])
	var colors := PackedColorArray([color])
	var clear := Color(color.r, color.g, color.b, 0.0)
	for i in range(n):
		vertices.append(points[i] - normals[i] * half)
		colors.append(color)
	for i in range(n):
		vertices.append(points[i] + normals[i] * half)
		colors.append(clear)
	var indices := PackedInt32Array()
	for i in range(n):
		var j := (i + 1) % n
		indices.append_array([0, 1 + i, 1 + j, 1 + i, 1 + n + i, 1 + n + j, 1 + i, 1 + n + j, 1 + j])
	return [indices, vertices, colors]


static func _old_outline_mesh(points: PackedVector2Array, color: Color, width: float) -> Array:
	var n := points.size()
	if n < 3 or width <= 0.0:
		return []
	var normals := _old_normals(points)
	var core := maxf(width - Painter.FEATHER, 0.0) * 0.5
	var edge := core + Painter.FEATHER
	var solid := color
	if width < Painter.FEATHER:
		solid = Color(color.r, color.g, color.b, color.a * width / Painter.FEATHER)
	var clear := Color(color.r, color.g, color.b, 0.0)
	var offsets := [-edge, -core, core, edge]
	var ring_colors := [clear, solid, solid, clear]
	var vertices := PackedVector2Array()
	var colors := PackedColorArray()
	for r in range(4):
		for i in range(n):
			vertices.append(points[i] + normals[i] * float(offsets[r]))
			colors.append(ring_colors[r])
	var indices := PackedInt32Array()
	for r in range(3):
		for i in range(n):
			var j := (i + 1) % n
			indices.append_array([r * n + i, (r + 1) * n + i, (r + 1) * n + j, r * n + i, (r + 1) * n + j, r * n + j])
	return [indices, vertices, colors]


func _test_remix() -> void:
	print("Remix (drawn character)")
	var library := CharacterLibrary.new()
	library.scan()
	var ids := []
	for info in library.available():
		ids.append(info.id)
	var wanted := ["remix", "kori", "ember", "lightbulb", "sherlock", "dracula", "pebble", "scarecrow", "jester", "frankie", "biscuit", "mochi", "twiga", "kibo", "hana", "lark", "rowan"]
	_check(wanted.all(func(id: String) -> bool: return ids.has(id)), "the library finds every character that comes with the app: %s" % [ids])
	_check(not ids.has("_templates"), "templates are not listed")
	var remix := library.load_character("remix")
	_check(remix is DrawnCharacter and remix.is_rigged, "Remix is drawn and rigged")
	_check(library.load_character("no-such-character") == library.built_in(), "an unknown character falls back to Remix")
	library.close_all()


func _test_brain() -> void:
	print("Brain")
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var settings := AppSettings.new()
	settings.persist = false
	var library := CharacterLibrary.new()
	library.scan()
	for id in ["remix", "kori", "ember", "lightbulb", "sherlock", "dracula", "pebble", "scarecrow", "jester", "frankie", "biscuit", "mochi", "twiga", "kibo", "hana", "lark", "rowan"]:
		var character := library.load_character(id)
		var rng := RandomNumberGenerator.new()
		rng.seed = 42
		var brain := MateBrain.new(clock, conductor, settings, character, rng)
		brain.height = 150.0
		brain.left_x = 0.0
		brain.right_x = 1600.0
		brain.floor_y = 900.0
		brain.place(800.0, 300.0)
		brain.drop()
		var seen := {}
		for i in range(60 * 90):
			brain.update(1.0 / 60.0)
			seen[brain.state] = true
			if is_nan(brain.foot_x) or brain.foot_x < 0.0 or brain.foot_x > 1600.0:
				_check(false, "%s stays on screen" % id)
				break
		_check(seen.has(MateBrain.State.FALL) and seen.has(MateBrain.State.IDLE), "%s falls and lands" % id)
		_check(is_equal_approx(brain.foot_y, 900.0), "%s stands on the floor" % id)
		brain.start_random_dance(2)
		brain.update(0.016)
		_check(brain.is_dancing(), "%s dances when asked" % id)
		brain.begin_drag()
		brain.drag_to(400.0, 200.0)
		brain.update(0.016)
		brain.end_drag()
		_check(brain.state == MateBrain.State.FALL, "%s falls when dropped in mid-air" % id)
		_check(brain.available_moves().size() == brain.all_moves().size(), "%s: every move is on to begin with" % id)
	library.close_all()


# ---- Actions, the other mates, the floor, break reminders ----------------------------------------

## A brain for [param character] standing on a floor at y = 900 on a 1600-wide screen, at [param x].
func _standing_brain(character: CharacterBase, settings: AppSettings, clock: BeatClock, conductor: Conductor,
		x: float, seed: int = 7) -> MateBrain:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var brain := MateBrain.new(clock, conductor, settings, character, rng)
	brain.height = 150.0
	brain.left_x = 0.0
	brain.right_x = 1600.0
	brain.top_y = 0.0
	brain.floor_y = 900.0
	brain.place(x, 900.0)
	return brain


## Runs [param brains] for [param seconds] at 60 frames a second, with the clock that [param now]
## (a one-element Array) drives moving on in step.
func _run(brains: Array, seconds: float, now: Array) -> void:
	for _i in range(roundi(seconds * 60.0)):
		now[0] += 1.0 / 60.0
		for brain: MateBrain in brains:
			brain.update(1.0 / 60.0)


## Settings for a brain that does nothing on its own, so a test sees only what it asked for.
func _quiet_settings() -> AppSettings:
	var settings := AppSettings.new()
	settings.persist = false
	settings.wander = false
	settings.auto_dance = false
	settings.auto_actions = false
	return settings


func _test_actions() -> void:
	print("Actions")
	# Where an action goes: straight lines between the pairs, from 0 at the start.
	var travel := ClipTravel.from_pairs([[2.0, 4.0], [1.0, 2.0], ["x", 1], [3.0, -50.0]])
	_check(travel != null and is_equal_approx(travel.at(0.0), 0.0) and is_equal_approx(travel.at(0.5), 1.0)
		and is_equal_approx(travel.at(1.5), 3.0) and is_equal_approx(travel.at(10.0), -ClipTravel.MAX_HEIGHTS),
		"travel: in order, straight lines, starting at 0, never further than %d heights" % ClipTravel.MAX_HEIGHTS)
	_check(is_equal_approx(travel.max_heights, 4.0) and is_equal_approx(travel.min_heights, -ClipTravel.MAX_HEIGHTS)
		and ClipTravel.from_pairs([["a", "b"]]) == null and ClipTravel.from_pairs("no") == null,
		"how far each way it goes, and nothing usable gives none")
	_check(SpritePackLoader.normalise_key("action_take_a_bow")[0] == "action_take_a_bow"
		and SpritePackLoader.normalise_key("wave")[0] == "dance_wave"
		and SpritePackLoader.pretty_name("action_take_a_bow") == "Take A Bow",
		"a clip named action_... is an action (any other new name is still a dance)")

	# A pack with actions of its own, made in the scratch folder: a picture per clip.
	var dir := SCRATCH.path_join("actor")
	DirAccess.make_dir_recursive_absolute(dir)
	for name in ["idle", "action_wave_4x1", "action_dash"]:
		var picture := Image.create(128 if name.contains("4x1") else 32, 48, false, Image.FORMAT_RGBA8)
		picture.fill_rect(Rect2i(4, 4, 20, 40), Color.CORNFLOWER_BLUE)
		picture.save_png(dir.path_join(name + ".png"))
	var manifest := FileAccess.open(dir.path_join("character.json"), FileAccess.WRITE)
	manifest.store_string('{"clips": {"action_dash": {"file": "action_dash.png", "name": "Dash", "travel": [[1, 2], [2, 0]]}}}')
	manifest.close()
	var loaded: Variant = SpritePackLoader.load_pack("actor", dir)
	_check(loaded is SpriteCharacter, "a pack with actions loads: %s" % (loaded if loaded is String else "yes"))
	if loaded is SpriteCharacter:
		var actor: SpriteCharacter = loaded
		var ids := []
		for action in actor.action_clips:
			ids.append([action.id, action.display_name, action.travel != null])
		_check(ids == [["action_dash", "Dash", true], ["action_wave", "Wave", false]] and actor.dance_clips.is_empty(),
			"its actions are listed, with their names and travel, and are not dances: %s" % [ids])
		var wave := actor.get_clip("action_wave").frames(true)
		_check(wave != null and not wave.loop and wave.frame_count() == 4, "an action plays once through unless it says it loops")
		actor.close()

	var clock := BeatClock.new()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var conductor := Conductor.new(clock)
	var settings := _quiet_settings()
	var library := CharacterLibrary.new()
	library.scan()
	var kori := library.load_character("kori")

	# An action waits for its pictures, which are read in the background, and then plays them all.
	var waiting := _standing_brain(kori, settings, clock, conductor, 400.0)
	waiting.do_action("action_skate_off")
	var waited := 0
	while waiting.clip() != "action_skate_off" and waited < 1000:
		OS.delay_msec(10)
		waiting.update(0.01)
		waited += 1
	_check(waiting.clip() == "action_skate_off" and waiting.is_acting() and waiting.clip_time < 0.05,
		"an action waits for its pictures to be read, then starts from its first frame (%.2f s)" % (waited / 100.0))
	(kori as SpriteCharacter).load_now(true)
	var brain := _standing_brain(kori, settings, clock, conductor, 400.0)
	var heard := []
	brain.happened.connect(func(what: String, detail: String) -> void: heard.append([what, detail]))
	_check(brain.do_action("action_skate_off") and brain.is_acting() and brain.current_action_name() == "Skate Off",
		"Kori does Skate Off when asked")
	_run([brain], 2.4, now)
	_check(brain.clip() == "action_skate_off" and brain.foot_x > 400.0 + 2.2 * 150.0,
		"it plays its own clip, and goes where the clip says: %d" % brain.foot_x)
	_check(heard.has(["action", "kori/action_skate_off"]), "and says so (for achievements and the like)")
	_run([brain], 4.0, now)
	_check(brain.state == MateBrain.State.IDLE and absf(brain.foot_x - 400.0) < 10.0, "then it stands about where it ends up")

	# Near the right-hand edge there is no room to skate off that way, so it goes the other way.
	brain.place(1500.0, 900.0)
	brain.do_action("action_skate_off")
	_run([brain], 2.4, now)
	_check(brain.foot_x < 1500.0 - 2.2 * 150.0, "with no room on one side, it goes the other way: %d" % brain.foot_x)
	_run([brain], 4.0, now)

	# A dance party waits for an action to finish; being picked up cuts it short.
	brain.place(800.0, 900.0)
	brain.do_action("action_skate_off")
	_run([brain], 0.5, now)
	conductor.set_party(true)
	_run([brain], 1.0, now)
	_check(brain.is_acting(), "a dance party waits for the action to finish")
	_run([brain], 6.0, now)
	_check(brain.is_dancing(), "and then the mate joins in")
	conductor.set_party(false)
	brain.do_action("action_skate_off")
	brain.begin_drag()
	_check(brain.state == MateBrain.State.DRAG and not brain.is_acting(), "picking it up cuts the action short")
	brain.end_drag()

	# Switched off, an action is left out; a character without actions does none.
	_check(brain.start_random_action(), "an action on its own, picked at random")
	settings.set_move_enabled(brain.action_key(kori.action_clips[0]), false)
	_check(brain.available_actions().is_empty() and not brain.start_random_action() and brain.all_actions().size() == 1,
		"an action that is switched off is never done unasked")
	var remix := library.load_character("remix")
	brain.do_action("action_skate_off")
	brain.set_character(remix)
	_check(not brain.is_acting() and not brain.do_action("action_skate_off") and remix.action_clips.is_empty(),
		"a character without the action stops it, and has none to do")

	# Among other mates: a journey is only set off on by itself where it fits between them, and the
	# others keep out of its way while it goes (see MateBrain.reach and MateCrowd).
	settings.set_move_enabled("kori/action_skate_off", true)
	var skater := _standing_brain(kori, settings, clock, conductor, 800.0)
	var left_one := _standing_brain(remix, settings, clock, conductor, 700.0, 2)
	var right_one := _standing_brain(remix, settings, clock, conductor, 900.0, 3)
	var three: Array[MateBrain] = [left_one, skater, right_one]
	MateCrowd.step(three, 1.0 / 60.0)
	_check(not skater.start_random_action(), "hemmed in by the others, it does not skate off by itself")
	right_one.place(1500.0, 900.0)
	MateCrowd.step(three, 1.0 / 60.0)
	_check(skater.start_random_action() and skater.reach().y > skater.foot_x + 2.0 * 150.0,
		"with room on one side it does, that way, and its journey is the floor it is about to cover")
	MateCrowd.step(three, 1.0 / 60.0)
	_check(right_one.free_span().x >= skater.reach().y, "the mate on that side leaves it room: %s past %s" % [
		right_one.free_span().x, skater.reach().y])
	library.close_all()


func _test_meet_ups() -> void:
	print("Meeting up")
	var clock := BeatClock.new()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var conductor := Conductor.new(clock)
	var settings := _quiet_settings()
	settings.wander = true
	var library := CharacterLibrary.new()
	library.scan()
	var remix := library.load_character("remix")
	var meet_ups := MeetUps.new(clock, conductor)
	var one := _standing_brain(remix, settings, clock, conductor, 500.0, 1)
	var two := _standing_brain(remix, settings, clock, conductor, 900.0, 2)
	meet_ups.add(one)
	meet_ups.add(two)
	_check(one.meet_ups() == meet_ups and meet_ups.mates.size() == 2, "mates join in")

	# Two mates a little way apart get together, say hello and dance in step.
	one.wake()
	two.wake()
	var met := false
	var together := false
	for _i in range(60 * 12):
		now[0] += 1.0 / 60.0
		one.update(1.0 / 60.0)
		two.update(1.0 / 60.0)
		met = met or (one.gathering() != null and one.gathering() == two.gathering())
		together = together or (one.is_dancing() and two.is_dancing() and one.current_move_name() == two.current_move_name()
			and one.gathering() != null)
	_check(met and together, "two mates a little way apart meet up and dance the same moves together")
	_run([one, two], 30.0, now)
	_check(one.gathering() == null and two.gathering() == null, "afterwards they go back to what they were doing")

	# Switched off, or on another screen, they keep to themselves.
	var three := _standing_brain(remix, settings, clock, conductor, 700.0, 3)
	three.left_x = 1600.0
	three.right_x = 3200.0
	three.place(1700.0, 900.0)
	meet_ups.add(three)
	_check(not three.open_to(one) and not one.open_to(three), "mates on different screens never meet")
	settings.mingle = false
	var lonely := _standing_brain(remix, settings, clock, conductor, 300.0, 4)
	var other := _standing_brain(remix, settings, clock, conductor, 450.0, 5)
	var apart := MeetUps.new(clock, conductor)
	apart.add(lonely)
	apart.add(other)
	_run([lonely, other], 10.0, now)
	_check(lonely.gathering() == null and other.gathering() == null, "with \"Meet up and dance together\" off, they do not")
	apart.clear()

	meet_ups.remove(two)
	_check(two.meet_ups() == null and not meet_ups.mates.has(two), "a mate that goes leaves")
	meet_ups.clear()
	library.close_all()


func _test_floor() -> void:
	print("The floor")
	var settings := _quiet_settings()
	_check(settings.floor_rise(2.0, 1000.0, 150.0) == 0.0, "the floor is the taskbar to begin with")
	settings.floor_height = 200.0
	_check(is_equal_approx(settings.floor_rise(1.5, 1000.0, 150.0), 300.0), "raised in points, at the screen's scale")
	settings.floor_height = 5000.0
	_check(is_equal_approx(settings.floor_rise(1.0, 1000.0, 150.0), 1000.0 - 165.0), "never so high a mate would not fit")
	settings.keep_on_floor = false
	_check(settings.floor_rise(1.0, 1000.0, 150.0) == 0.0, "and not raised at all without a floor")
	settings.keep_on_floor = true

	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var brain := _standing_brain(library.load_character("remix"), settings, clock, conductor, 800.0)
	brain.begin_drag()
	brain.drag_to(900.0, 1100.0)
	brain.update(1.0 / 60.0)
	_check(is_equal_approx(brain.foot_y, 900.0) and is_equal_approx(brain.foot_x, 900.0),
		"carried down past the floor, a mate slides along it")
	brain.end_drag()
	settings.keep_on_floor = false
	brain.begin_drag()
	brain.drag_to(900.0, 1100.0)
	brain.update(1.0 / 60.0)
	_check(is_equal_approx(brain.foot_y, 1100.0), "without the floor it can be carried below where it stands")
	brain.end_drag()
	library.close_all()


# ---- Perching on other programs' windows ---------------------------------------------------

## A window as [method DesktopInfo.windows] gives it, for DesktopInfo.fake.
static func _window(id: int, rect: Rect2i, own: bool = false) -> Dictionary:
	return {"id": id, "rect": rect, "own": own, "maximised": false}


## Runs [param brain] for [param seconds] at 60 frames a second with [param perches] following the
## window it stands on, as the app does (Perches first, then the mate), and the clock that
## [member _perch_now] drives moving on in step. Returns the states it was in.
func _perch_run(brain: MateBrain, perches: Perches, seconds: float) -> Dictionary:
	var seen := {}
	for _i in range(roundi(seconds * 60.0)):
		_perch_now[0] += 1.0 / 60.0
		var standing := PackedInt64Array()
		if brain.ledge_id() != 0:
			standing.append(brain.ledge_id())
		perches.update(1.0 / 60.0, standing, true)
		brain.update(1.0 / 60.0)
		seen[brain.state] = true
	return seen


## [method _perch_run] for several mates at once, until [param done] says so, for at most
## [param seconds]. Returns true if it did. With [param bumping], the mates bump into each other
## after every frame, as the app has them do ([method BuddyDesktopApp.bump_mates]).
func _perch_run_mates(brains: Array[MateBrain], perches: Perches, seconds: float, done: Callable,
		bumping: bool = false) -> bool:
	for _i in range(roundi(seconds * 60.0)):
		_perch_now[0] += 1.0 / 60.0
		var standing := PackedInt64Array()
		for brain in brains:
			if brain.ledge_id() != 0 and not standing.has(brain.ledge_id()):
				standing.append(brain.ledge_id())
		perches.update(1.0 / 60.0, standing, true)
		for brain in brains:
			brain.update(1.0 / 60.0)
		if bumping:
			MateCrowd.step(brains, 1.0 / 60.0)
		if done.call():
			return true
	return false


## One frame of [param app]'s mates, [param dt] seconds long, in the order the app runs them: its
## Perches first (see [member Node.process_priority]), then every stage.
func _perch_app_frame(app: BuddyDesktopApp, dt: float) -> void:
	if app.perches != null:
		app.perches._process(dt)
	for stage in app.stages:
		stage._process(dt)


func _test_perching() -> void:
	print("Perching on windows")
	# The ledges: each window's top edge, less what the windows in front cover.
	var one := Perches.ledges_of([_window(7, Rect2i(500, 500, 600, 300))])
	_check(one.size() == 1 and one[0].id == 7 and one[0].y == 500.0 and one[0].from_x == 500.0 and one[0].to_x == 1100.0,
		"a window's top edge is a ledge across its width: %s" % [one])
	var cut := Perches.ledges_of([_window(9, Rect2i(700, 497, 100, 300)), _window(7, Rect2i(500, 500, 600, 300))])
	var pieces := PackedStringArray()
	for ledge in cut:
		pieces.append("%d:%d-%d" % [ledge.id, ledge.from_x, ledge.to_x])
	_check(pieces == PackedStringArray(["9:700-800", "7:500-700", "7:800-1100"]),
		"a window in front (even one starting a little above the edge) cuts it in two, highest first: %s" % [pieces])
	var below := Perches.ledges_of([_window(9, Rect2i(700, 520, 100, 300)), _window(7, Rect2i(500, 500, 600, 300))])
	_check(below.size() == 2 and below[0].id == 7 and below[0].width() == 600.0, "one below the edge does not")
	_check(Perches.ledges_of([_window(3, Rect2i(0, 100, 900, 900), true), _window(7, Rect2i(500, 500, 600, 300))]).size() == 1
		and Perches.ledges_of([_window(4, Rect2i(10, 10, 0, 40)), {"id": 5}, "nonsense"]).is_empty(),
		"the app's own windows are no ledges and hide none; an empty window or a broken entry gives nothing")

	var clock := BeatClock.new()
	_perch_now = [0.0]
	clock.time_source = func() -> float: return _perch_now[0]
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var settings := _quiet_settings()
	var remix := library.load_character("remix")
	var windows: Array = [_window(7, Rect2i(500, 500, 600, 300)), _window(8, Rect2i(1200, 300, 300, 600))]
	DesktopInfo.fake = {"windows": windows}
	var perches := Perches.new()
	perches.update(0.0, PackedInt64Array(), true)
	_check(perches.ledges.size() == 2 and perches.polls == 1, "Perches asks for the windows straight away: %s" % [perches.ledges])

	# Dropped above a window, a mate lands on its title bar, and stays on it.
	var brain := _standing_brain(remix, settings, clock, conductor, 800.0)
	brain.ledges = perches
	brain.place(800.0, 300.0)
	brain.drop()
	var seen := _perch_run(brain, perches, 3.0)
	_check(brain.perched() and brain.ledge_id() == 7 and brain.foot_y == 500.0 and brain.on_floor() and seen.has(MateBrain.State.FALL),
		"dropped above a window, a mate lands on its title bar (%s, %s, on %d)" % [brain.foot_x, brain.foot_y, brain.ledge_id()])
	_check(brain.ground_below() == 500.0, "where it would come down is that title bar")
	var span := brain.walk_span()
	_check(is_equal_approx(span.x, 500.0 + MateBrain.LEDGE_INSET * 150.0) and is_equal_approx(span.y, 1100.0 - MateBrain.LEDGE_INSET * 150.0),
		"it walks only along the title bar, clear of its ends: %s" % [span])
	brain.walk_to(1500.0)
	_perch_run(brain, perches, 6.0)
	_check(brain.perched() and is_equal_approx(brain.foot_x, span.y) and brain.foot_y == 500.0,
		"sent past the end, it stops at the end: %s" % [brain.foot_x])
	brain.walk_to(800.0)
	_perch_run(brain, perches, 6.0)

	# It rides along with the window, whichever way it moves.
	windows[0] = _window(7, Rect2i(540, 470, 600, 300))
	DesktopInfo.fake = {"windows": windows}
	var x_before := brain.foot_x
	_perch_run(brain, perches, 0.5)
	_check(brain.perched() and is_equal_approx(brain.foot_x, x_before + 40.0) and brain.foot_y == 470.0 and perches.is_moving(7),
		"when its window moves, it rides along with it (%s, %s)" % [brain.foot_x - x_before, brain.foot_y])
	_perch_run(brain, perches, Perches.MOVING_SECONDS + 0.2)
	_check(not perches.is_moving(7), "and once the window keeps still, it is looked at less often again")

	# A window jumping far (snapped to a side, say) leaves it behind, falling.
	windows[0] = _window(7, Rect2i(540, 120, 600, 300))
	DesktopInfo.fake = {"windows": windows}
	seen = _perch_run(brain, perches, 3.0)
	_check(not brain.perched() and seen.has(MateBrain.State.FALL) and brain.foot_y == 900.0,
		"a window that jumps away leaves it to fall to the floor (%s)" % [brain.foot_y])
	windows[0] = _window(7, Rect2i(500, 500, 600, 300))
	DesktopInfo.fake = {"windows": windows}
	perches.refresh_now()

	# Let go of with its feet just inside a title bar, it stands on top; deeper in, it falls through.
	brain.begin_drag()
	brain.drag_to(800.0, 520.0)
	brain.update(1.0 / 60.0)
	_check(brain.ground_below() == 500.0, "carried with its feet just inside a title bar, its shadow is on top of it")
	brain.end_drag()
	brain.update(1.0 / 60.0)
	_check(brain.perched() and brain.ledge_id() == 7 and brain.foot_y == 500.0, "let go of there, it stands on top of the window")
	brain.begin_drag()
	brain.drag_to(800.0, 650.0)
	brain.update(1.0 / 60.0)
	brain.end_drag()
	_perch_run(brain, perches, 3.0)
	_check(not brain.perched() and brain.foot_y == 900.0, "let go of in the middle of a window, it falls past it to the floor")
	brain.place(800.0, 300.0)
	brain.drop(0.0, 0.0, true)
	_perch_run(brain, perches, 3.0)
	_check(not brain.perched() and brain.foot_y == 900.0, "dropped \"through\", it falls past the windows to the floor")

	# A window in front that comes over the spot it stands on, or the window going, makes it fall.
	brain.place(800.0, 300.0)
	brain.drop()
	_perch_run(brain, perches, 3.0)
	windows.push_front(_window(9, Rect2i(700, 450, 200, 300)))
	DesktopInfo.fake = {"windows": windows}
	perches.refresh_now()
	_perch_run(brain, perches, MateBrain.COVER_GRACE * 0.5)
	_check(brain.perched(), "a window coming over the spot it stands on gives it a moment")
	seen = _perch_run(brain, perches, 3.0)
	_check(not brain.perched() and seen.has(MateBrain.State.FALL) and brain.foot_y == 900.0,
		"and then it falls (%s)" % [brain.foot_y])
	windows.pop_front()
	DesktopInfo.fake = {"windows": windows}
	perches.refresh_now()
	brain.place(800.0, 300.0)
	brain.drop()
	_perch_run(brain, perches, 3.0)
	windows.remove_at(0)
	DesktopInfo.fake = {"windows": windows}
	var changed := {}
	for _i in range(ceili(Perches.FOLLOW_SECONDS * 60.0) + 1):
		changed.merge(perches.update(1.0 / 60.0, PackedInt64Array([7]), true))
	_check(changed.has(7) and changed[7] == null and perches.ledges_of_window(7).is_empty(),
		"a window that closes is seen to be gone within %s s, and forgotten: %s" % [Perches.FOLLOW_SECONDS, changed])
	seen = _perch_run(brain, perches, 3.0)
	_check(not brain.perched() and seen.has(MateBrain.State.FALL) and brain.foot_y == 900.0, "and the mate on it falls to the floor")
	windows.push_front(_window(7, Rect2i(500, 500, 600, 300)))
	DesktopInfo.fake = {"windows": windows}
	perches.refresh_now()

	# Getting down: it walks to the nearer end and hops off, onto the floor.
	brain.place(600.0, 300.0)
	brain.drop()
	_perch_run(brain, perches, 3.0)
	_check(brain.get_down(), "asked to get down, it sets off")
	seen = _perch_run(brain, perches, 8.0)
	_check(not brain.perched() and brain.foot_y == 900.0 and brain.foot_x < 500.0 and seen.has(MateBrain.State.WALK),
		"it walks off the nearer end of the title bar and hops down (%s, %s)" % [brain.foot_x, brain.foot_y])
	_check(not brain.get_down(), "on the floor there is nothing to get down from")

	# Climbing up: with a run and a leap onto a window whose side does not come down to the floor...
	brain.place(250.0, 900.0)
	brain.update(1.0 / 60.0)
	_check(brain.can_climb() and brain.climb_onto(7), "on the floor, it can get up onto a window")
	seen = _perch_run(brain, perches, 12.0)
	_check(brain.perched() and brain.ledge_id() == 7 and brain.foot_y == 500.0 and seen.has(MateBrain.State.CLIMB)
		and seen.has(MateBrain.State.FALL), "it leaps up onto one whose side does not reach the floor (%s, %s, on %d)" % [brain.foot_x, brain.foot_y, brain.ledge_id()])
	var speed := MateBrain.leap_speed(Vector2(100.0, 900.0), Vector2(400.0, 500.0), 150.0, 0.0)
	_check(speed.y < 0.0 and speed.x > 0.0, "a leap sets off up and towards the window: %s" % [speed])
	brain.get_down()
	_perch_run(brain, perches, 8.0)
	# ...and up the side of one that comes down to the floor, turned on its side, and over the top.
	brain.place(1000.0, 900.0)
	brain.update(1.0 / 60.0)
	_check(brain.climb_onto(8), "it can climb up a window whose side comes down to the floor")
	var climbed_up := false
	var turned := false
	for _i in range(60 * 15):
		_perch_now[0] += 1.0 / 60.0
		perches.update(1.0 / 60.0, PackedInt64Array([brain.ledge_id()]) if brain.perched() else PackedInt64Array(), true)
		brain.update(1.0 / 60.0)
		if brain.climbing_up():
			climbed_up = true
			turned = turned or absf(brain.body.spin) > 60.0
		if brain.perched():
			break
	_check(climbed_up and turned and brain.perched() and brain.ledge_id() == 8 and brain.foot_y == 300.0,
		"up its side it goes, turned on its side, and over the top onto the title bar (%s, %s)" % [brain.foot_x, brain.foot_y])
	_check(not brain.can_climb() and not brain.climb_onto(), "up on a window, it climbs no further")

	# The window moves while it climbs: it climbs on up the window where it is now, and a reminder or a
	# pat on the way does not pull it off the wall.
	brain.get_down()
	_perch_run(brain, perches, 8.0)
	brain.place(1000.0, 900.0)
	brain.update(1.0 / 60.0)
	brain.climb_onto(8)
	var on_the_wall := false
	for _i in range(60 * 10):
		_perch_now[0] += 1.0 / 60.0
		perches.update(1.0 / 60.0, PackedInt64Array(), true)
		brain.update(1.0 / 60.0)
		if brain.climbing_up():
			on_the_wall = true
			break
	brain.remind(MateBrain.ACT_HOP)
	_check(on_the_wall and not brain.pet() and not brain.feed() and brain.climbing_up(),
		"halfway up a window, a reminder is a hop, and a pat or a treat waits: it climbs on")
	windows[1] = _window(8, Rect2i(1260, 300, 300, 600))
	DesktopInfo.fake = {"windows": windows}
	perches.refresh_now()
	_perch_run(brain, perches, 8.0)
	_check(brain.perched() and brain.ledge_id() == 8 and brain.foot_x >= 1260.0 and brain.foot_y == 300.0,
		"the window moved while it climbed, and it climbed on up it, onto its title bar where it is now (%s)" % [brain.foot_x])
	windows[1] = _window(8, Rect2i(1200, 300, 300, 600))
	DesktopInfo.fake = {"windows": windows}
	perches.refresh_now()

	# No gravity, or a game: off the window.
	settings.gravity = false
	brain.update(1.0 / 60.0)
	_check(not brain.perched() and brain.state != MateBrain.State.FALL and brain.foot_y == 300.0,
		"with gravity switched off, it is off the window but stays where it is")
	settings.gravity = true
	brain.place(800.0, 300.0)
	brain.drop()
	_perch_run(brain, perches, 3.0)
	brain.playing = true
	_perch_run(brain, perches, 3.0)
	_check(not brain.perched() and brain.foot_y == 900.0 and not brain.can_climb(), "in a game, it comes down to the floor, and stays there")
	brain.playing = false

	# On its own: now and then it climbs up onto a window, and after a while it gets down again.
	var wandering := AppSettings.new()
	wandering.persist = false
	var free := _standing_brain(remix, wandering, clock, conductor, 300.0, 11)
	free.ledges = perches
	var perched_for := 0.0
	var times_up := 0
	var was_up := false
	for _i in range(60 * 60 * 12):
		_perch_now[0] += 1.0 / 60.0
		perches.update(1.0 / 60.0, PackedInt64Array([free.ledge_id()]) if free.perched() else PackedInt64Array(), true)
		free.update(1.0 / 60.0)
		if free.perched():
			perched_for += 1.0 / 60.0
			if not was_up:
				times_up += 1
		was_up = free.perched()
	_check(times_up >= 2 and perched_for > 40.0 and perched_for < 0.6 * 12.0 * 60.0,
		"left to itself, it climbs up onto the windows now and then (%d times, %d s of 12 minutes up there)" % [times_up, perched_for])

	# Riding along, more closely: the windows as they were, and the mate sitting on one.
	DesktopInfo.fake = {"windows": windows}
	perches.refresh_now()
	brain.place(800.0, 300.0)
	brain.drop()
	_perch_run(brain, perches, 3.0)
	brain.sit()
	_perch_run(brain, perches, Perches.MOVING_SECONDS + 0.2)
	# A move first seen when every window is asked for is a move all the same.
	windows[0] = _window(7, Rect2i(520, 500, 600, 300))
	DesktopInfo.fake = {"windows": windows}
	var x_was := brain.foot_x
	var moving_before := perches.is_moving(7)
	perches.refresh_soon()
	_perch_run(brain, perches, 1.0 / 60.0)
	_check(brain.perched() and not moving_before and perches.is_moving(7) and is_equal_approx(brain.foot_x, x_was + 20.0),
		"a move first seen when every window is asked for has the window looked at every frame too (%s)" % [brain.foot_x - x_was])
	_perch_run(brain, perches, Perches.MOVING_SECONDS + 0.2)
	# Resized by its left side, the title bar under its feet stays where it was, and so does the mate.
	var x_sat := brain.foot_x
	for k in range(1, 21):
		windows[0] = _window(7, Rect2i(520 + 10 * k, 500, 600 - 10 * k, 300))
		DesktopInfo.fake = {"windows": windows}
		_perch_run(brain, perches, 1.0 / 60.0)
	_perch_run(brain, perches, 0.5)
	var resized_by := brain.foot_x - x_sat
	windows[0] = _window(7, Rect2i(750, 500, 400, 300))
	DesktopInfo.fake = {"windows": windows}
	_perch_run(brain, perches, 0.5)
	_check(brain.perched() and absf(resized_by) < 0.5 and is_equal_approx(brain.foot_x, x_sat + 30.0),
		"a window resized by its left side leaves it where it was (%+d px), and moved, carries it along (%+d px)" % [
			resized_by, brain.foot_x - x_sat])
	windows[0] = _window(7, Rect2i(500, 500, 600, 300))

	# Its window is picked up by the title bar, which brings it to the front, and carried to where a
	# window was in front of it: as the window begins to move, every window is asked for again, so the
	# one that was in front no longer covers it, and the mate stays on.
	var in_front := _window(9, Rect2i(700, 450, 400, 400))
	DesktopInfo.fake = {"windows": [in_front, _window(7, Rect2i(200, 500, 800, 400))]}
	perches.refresh_now()
	brain.place(400.0, 300.0)
	brain.drop()
	_perch_run(brain, perches, 3.0)
	brain.sit()
	var sat_on := brain.perched() and brain.ledge_id() == 7 and perches.ledges_of_window(7).size() == 1
	perches.refresh_now()  # (so the windows are not asked for again for a second, as the move begins)
	for k in range(1, 31):
		DesktopInfo.fake = {"windows": [_window(7, Rect2i(200 + roundi(400.0 * k / 30.0), 500, 800, 400)), in_front]}
		_perch_run(brain, perches, 1.0 / 60.0)
	_perch_run(brain, perches, 1.0)
	_check(sat_on and brain.perched() and brain.ledge_id() == 7 and brain.foot_x > 750.0,
		"its window picked up and carried under where another was in front of it, it rides along (%s)" % [brain.foot_x])
	DesktopInfo.fake = {"windows": windows}
	perches.refresh_now()

	# Gravity switched off from the menu halfway up a window's side, or on the hop over its top: it
	# stops there and stands upright, as any mate does without gravity; back on, down it comes.
	for part: int in [1, 2]:
		brain.place(1000.0, 900.0)
		brain.update(1.0 / 60.0)
		var set_off := brain.climb_onto(8)
		for _i in range(60 * 15):
			_perch_run(brain, perches, 1.0 / 60.0)
			if brain.climbing_up() and int(brain.get("_climb_part")) == part and (part == 2 or brain.foot_y < 600.0):
				break
		var up_at := Vector2(brain.foot_x, brain.foot_y)
		var on_the_way := brain.climbing_up() and up_at.y < 900.0
		settings.set("gravity", false)
		settings.save()
		_perch_run(brain, perches, 3.0 / 60.0)
		var stopped := brain.state != MateBrain.State.CLIMB
		_perch_run(brain, perches, 0.5)
		var standing := brain.on_floor() and absf(brain.body.spin) < 0.5 and brain.climb_target() == 0 and not brain.perched() \
				and Vector2(brain.foot_x, brain.foot_y).distance_to(up_at) < 0.5
		settings.gravity = true
		seen = _perch_run(brain, perches, 3.0)
		_check(set_off and on_the_way and stopped and standing and seen.has(MateBrain.State.FALL) and brain.foot_y == 900.0
			and not brain.perched(), "gravity switched off %s, it stops there, upright; back on, it falls to the floor (%s, %s)" % [
				"halfway up a window's side" if part == 1 else "on the hop over a window's top", up_at, MateBrain.State.keys()[brain.state]])

	# Perching switched off while it walks over to a window to climb it (its stage hands it no ledges
	# any more): it gives up the climb and stands there, with no script error.
	var errors_before := _script_errors.count
	brain.place(700.0, 900.0)
	brain.update(1.0 / 60.0)
	var walking := brain.climb_onto(8) and brain.state == MateBrain.State.WALK
	_perch_run(brain, perches, 0.5)
	brain.ledges = null
	for _i in range(60 * 15):
		_perch_run(brain, perches, 1.0 / 60.0)
		if brain.state != MateBrain.State.WALK:
			break
	_check(walking and _script_errors.count == errors_before and brain.on_floor() and brain.state != MateBrain.State.WALK
		and brain.state != MateBrain.State.CLIMB and brain.climb_target() == 0 and brain.foot_y == 900.0,
		"perching switched off on its way to a window, it gives up the climb and stands there (%s, at %d)" % [
			MateBrain.State.keys()[brain.state], brain.foot_x])
	brain.ledges = perches

	# Sent up onto a window, or down off one (from its menu, say), with another mate sitting beside it
	# and no get-together between them yet: it goes all the way, and does not stop on the way to say
	# hello; nor does the other one call it over.
	var meet_ups := MeetUps.new(clock, conductor)
	var climber := _standing_brain(remix, settings, clock, conductor, 1000.0, 3)
	var neighbour := _standing_brain(remix, settings, clock, conductor, 1000.0, 4)
	var both: Array[MateBrain] = [climber, neighbour]
	neighbour.place(1000.0 - float(climber.call("_meeting_gap", neighbour)), 900.0)
	for each in both:
		each.ledges = perches
		meet_ups.add(each)
		each.sit()
	var climbed := climber.climb_onto(8) and _perch_run_mates(both, perches, 20.0, func() -> bool: return climber.perched())
	_check(climbed and climber.ledge_id() == 8 and climber.get("_gathering") == null,
		"sent up onto a window with another mate sitting beside it, it climbs all the way up (%s, on %d)" % [
			MateBrain.State.keys()[climber.state], climber.ledge_id()])
	for each in both:
		each.place(700.0 + (0.0 if each == climber else float(climber.call("_meeting_gap", neighbour))), 300.0)
		each.drop()
	var both_up := _perch_run_mates(both, perches, 5.0, func() -> bool:
		return climber.perched() and neighbour.perched() and climber.state != MateBrain.State.FALL \
				and neighbour.state != MateBrain.State.FALL)
	for each in both:
		each.leave_gathering(false)
		each.set("_mingle_rest", 0.0)
		each.sit()
	var got_down := climber.get_down() and _perch_run_mates(both, perches, 20.0, func() -> bool:
		return not climber.perched() and climber.on_floor() and climber.state != MateBrain.State.FALL)
	_check(both_up and got_down and climber.foot_y == 900.0 and neighbour.perched(),
		"and sent down off one with another sitting beside it up there, it gets down (%s, on %d)" % [
			MateBrain.State.keys()[climber.state], climber.ledge_id()])
	meet_ups.clear()

	# The same with another mate beside it standing there, wanting company straight away; or sitting
	# in its way (between it and the foot of the window, or the nearer end of its ledge), with the
	# mates bumping into each other as in the app: it gets there, and no get-together stops it.
	# (sent_past sends a mate up onto window 8 from 1000, whose foot is to the right, or down off
	# window 7 from 700, whose nearer end is to the left, and says where it got to: "up on 8", "down",
	# or what it was doing instead.)
	var sent_past := func(up: bool, in_way: bool, standing: bool, bumping: bool) -> String:
		var mates := MeetUps.new(clock, conductor)
		var going := _standing_brain(remix, settings, clock, conductor, 1000.0 if up else 700.0, 3)
		var other := _standing_brain(remix, settings, clock, conductor, 1000.0, 4)
		var pair: Array[MateBrain] = [going, other]
		if not up:
			pair.reverse()  # (going down, it comes second in the list the mates are moved and bumped in, as either may in the app)
		# (In the way: to the right of it on the floor, to the left of it on the window.)
		var other_x := going.foot_x + (1.0 if up == in_way else -1.0) * float(going.call("_meeting_gap", other))
		other.place(other_x, 900.0)
		for each in pair:
			each.ledges = perches
			mates.add(each)
		if not up:
			going.place(going.foot_x, 300.0)
			other.place(other_x, 300.0)
			for each in pair:
				each.drop()
			_perch_run_mates(pair, perches, 5.0, func() -> bool:
				return going.perched() and other.perched() and going.state != MateBrain.State.FALL \
						and other.state != MateBrain.State.FALL)
		for each in pair:
			each.leave_gathering(false)
			each.set("_mingle_rest", 0.0)
			each.sit()
		if standing:
			other.wake()
			other.set("_state_duration", 30.0)  # (it stands there all the while)
		var met := [false]
		var arrived := func() -> bool:
			met[0] = met[0] or going.gathering() != null
			if up:
				return going.perched()
			return not going.perched() and going.on_floor() and going.state != MateBrain.State.FALL
		var set_off: bool = going.climb_onto(8) if up else going.get_down()
		var there := set_off and _perch_run_mates(pair, perches, 20.0, arrived, bumping)
		mates.clear()
		if there and not met[0] and (going.ledge_id() == 8 if up else going.foot_y == 900.0 and other.perched()):
			return "up on 8" if up else "down"
		return "%s at %d, on %d%s" % [MateBrain.State.keys()[going.state], going.foot_x, going.ledge_id(),
			", at a get-together" if met[0] else ""]
	var standing_up: String = sent_past.call(true, false, true, false)
	var standing_down: String = sent_past.call(false, false, true, false)
	_check(standing_up == "up on 8" and standing_down == "down",
		"with another standing beside it that wants company straight away, it climbs all the way up (%s), and gets down (%s)" % [
			standing_up, standing_down])
	var past_up: String = sent_past.call(true, true, false, true)
	_check(past_up == "up on 8",
		"sent up onto a window with another sitting in its way, the mates bumping into each other, it walks past it and climbs up (%s)" % past_up)
	var past_down: String = sent_past.call(false, true, false, true)
	_check(past_down == "down",
		"and sent down off one with another sitting in its way up there, it walks past it and gets down (%s)" % past_down)

	# Turned back on its way down off a window (it walked into a mate carried by the mouse, say, or
	# one in the air), it gives that up: it may no longer walk off the end, and is not on its way.
	var turned_back := 0
	var still_going := 0
	for k in range(10):
		var walker := _standing_brain(remix, settings, clock, conductor, 800.0, 20 + k)
		walker.ledges = perches
		walker.place(800.0, 300.0)
		walker.drop()
		_perch_run(walker, perches, 3.0)
		var going_down := walker.get_down()
		_perch_run(walker, perches, 0.5)
		walker.walk_blocked(walker.walking_direction())
		if going_down and walker.state == MateBrain.State.WALK:
			turned_back += 1
		var along := walker.walk_span()
		if walker.on_its_way() or along.x < 500.0 or along.y > 1100.0:
			still_going += 1
	_check(turned_back > 0 and still_going == 0,
		"turned back on its way down off a window, it is no longer on its way, nor may it walk off the end (%d of 10 turned back, %d still going)" % [
			turned_back, still_going])
	# But one all but off the end already, past the part of the window it walks about on, goes on and
	# hops down, rather than jumping back onto the window in one frame. (The left end of window 7 is at
	# 500: each walker is 3 to 21 px past that part when it is turned back.)
	var after_turned := 0.0
	var hopped_down := 0
	for k in range(4):
		var walker := _standing_brain(remix, settings, clock, conductor, 650.0, 30 + k)
		walker.ledges = perches
		walker.place(650.0, 300.0)
		walker.drop()
		_perch_run(walker, perches, 3.0)
		walker.get_down()
		for _i in range(600):
			_perch_run(walker, perches, 1.0 / 60.0)
			if walker.foot_x < 500.0 + MateBrain.LEDGE_INSET * walker.height - 3.0 - 6.0 * k:
				break
		var was := walker.foot_x
		walker.walk_blocked(walker.walking_direction())
		_perch_run(walker, perches, 1.0 / 60.0)
		after_turned = maxf(after_turned, absf(walker.foot_x - was))
		_perch_run(walker, perches, 3.0)
		if not walker.perched() and walker.foot_y == 900.0:
			hopped_down += 1
	_check(after_turned < 2.0 and hopped_down == 4,
		"and one turned back when all but off the end goes on and hops down, rather than jumping back onto the window (%.1f px in the frame after at most, a step being 1.4; %d of 4 down)" % [
			after_turned, hopped_down])

	# But a mate thrown at one on its way, or carried into it by the mouse, still bumps into it, as
	# before: only mates standing on the same floor pass each other. (bumped_by sends a mate up onto
	# window 8 from 900, throws the other at it from the right or carries it into it, and says whether
	# that one kept to its side or went through it.)
	var bumped_by := func(carried: bool) -> String:
		var going := _standing_brain(remix, settings, clock, conductor, 900.0, 3)
		var other := _standing_brain(remix, settings, clock, conductor, 1300.0, 4)
		var pair: Array[MateBrain] = [going, other]
		if carried:
			pair.reverse()  # (carried, the other comes first in the list the mates are moved and bumped in, as either may in the app)
		for each in pair:
			each.ledges = perches
		going.sit()
		var not_yet := func() -> bool: return false
		var set_off := going.climb_onto(8)
		_perch_run_mates(pair, perches, 0.5, not_yet, true)
		set_off = set_off and going.on_its_way()
		var at := [going.foot_x + 160.0]
		if carried:
			other.begin_drag()
			other.drag_to(at[0], 900.0)
		else:
			other.place(at[0], 860.0)
			other.drop(-700.0, -60.0)
		var through := [false]
		var watch := func() -> bool:
			if carried:
				at[0] -= 150.0 / 60.0
				other.drag_to(at[0], 900.0)
			through[0] = through[0] or other.foot_x < going.foot_x
			return false
		_perch_run_mates(pair, perches, 3.0, watch, true)
		other.end_drag()
		if not set_off:
			return "it did not set off"
		return "%s, at %d; the one on its way %s at %d, on %d" % ["went through it" if through[0] else "kept to its side",
			other.foot_x, MateBrain.State.keys()[going.state], going.foot_x, going.ledge_id()]
	var thrown_at: String = bumped_by.call(false)
	var carried_into: String = bumped_by.call(true)
	_check(thrown_at.begins_with("kept") and carried_into.begins_with("kept"),
		"a mate thrown at one on its way still bumps into it (%s), and one carried into it pushes it aside (%s)" % [
			thrown_at, carried_into])

	# Sent up onto a window whose side does not reach the floor, with another mate standing or sitting
	# where it leaps from, or just past it towards the window, and the mates bumping into each other:
	# it leaps past the other onto the title bar, rather than being knocked straight up by it and back
	# down. So too past one three times its size a body past the spot, whose head is above the title
	# bar where it comes down: it leaps past it until it lands, not only to the top of its leap. Should
	# the window go once it has leapt, it still falls, past the other, and once down the two bump into
	# each other again. (leapt_past sends a mate up onto window 7 from 250, with the other, 150 tall
	# unless asked otherwise, that many of its bodies past the spot it leaps from, and says where it
	# got to: "up on 7", or "down past it" with the window gone, or what it was doing instead.)
	var leapt_past := func(past: float, sitting: bool, window_goes: bool = false, other_height: float = 150.0) -> String:
		var mates := MeetUps.new(clock, conductor)
		var going := _standing_brain(remix, settings, clock, conductor, 250.0, 3)
		var other := _standing_brain(remix, settings, clock, conductor, 250.0, 4)
		other.height = other_height
		var pair: Array[MateBrain] = [going, other]
		for each in pair:
			each.ledges = perches
			mates.add(each)
			each.sit()
		var set_off: bool = going.climb_onto(7) and going.get("_climb_how") == "leap"
		# (The spot it leaps from is a height short of where it comes down; the window is to its right.)
		other.place(float(going.get("_climb_x")) + past * 2.0 * MateCrowd.half_width(other), 900.0)
		if not sitting:
			other.wake()
			other.set("_state_duration", 30.0)  # (it stands there all the while)
		var never := func() -> bool: return false
		var there := false
		if window_goes:
			var leapt: bool = set_off and _perch_run_mates(pair, perches, 15.0, func() -> bool:
				return going.state == MateBrain.State.FALL, true)
			DesktopInfo.fake = {"windows": [_window(8, Rect2i(1200, 300, 300, 600))]}
			perches.refresh_now()
			there = leapt and _perch_run_mates(pair, perches, 5.0, func() -> bool:
				return going.on_floor() and going.state != MateBrain.State.FALL, true)
			var bumping_again := not MateCrowd.passing(going, other)
			DesktopInfo.fake = {"windows": windows}
			perches.refresh_now()
			there = there and bumping_again and going.foot_y == 900.0 and going.foot_x > other.foot_x
		else:
			there = set_off and _perch_run_mates(pair, perches, 15.0, func() -> bool: return going.perched(), true)
			there = there and going.ledge_id() == 7 and going.foot_y == 500.0
		_perch_run_mates(pair, perches, 1.0, never, true)
		mates.clear()
		var inside := MateCrowd.overlap(going, other) > 0.0 and absf(going.foot_y - other.foot_y) < MateCrowd.BODY_HEIGHT * going.height
		if there and not inside:
			return "down past it" if window_goes else "up on 7"
		return "%s at %d,%d, on %d%s" % [MateBrain.State.keys()[going.state], going.foot_x, going.foot_y, going.ledge_id(),
			", inside the other" if inside else ""]
	var by_standing := PackedStringArray()
	var by_sitting := PackedStringArray()
	for past: float in [0.0, 0.5, 1.0]:
		var stood: String = leapt_past.call(past, false)
		var sat: String = leapt_past.call(past, true)
		by_standing.append(stood)
		by_sitting.append(sat)
	_check(by_standing.count("up on 7") == 3,
		"sent up onto a window whose side does not reach the floor, with another standing where it leaps from, half a body past it or a body past it, the mates bumping into each other, it leaps past it onto the title bar (%s)" % [
			", ".join(by_standing)])
	_check(by_sitting.count("up on 7") == 3, "and with another sitting there (%s)" % [", ".join(by_sitting)])
	var past_big: String = leapt_past.call(1.0, false, false, 450.0)
	_check(past_big == "up on 7",
		"and past one three times its size standing a body past the spot, its head above the title bar where it comes down (%s)" % past_big)
	var window_gone: String = leapt_past.call(0.0, false, true)
	_check(window_gone == "down past it",
		"its window gone once it has leapt past the other, it still falls, past it, and once down the two bump into each other again (%s)" % window_gone)

	# A leap that misses is over once the leaper falls past the height of the title bar it leapt for:
	# it falls on as any mate does, so it comes down on the head of a mate on the floor, or beside it,
	# not inside it. Its window gone once it has leapt, with another standing where it then comes down
	# (two and a half bodies past the spot it leaps from); or knocked back by a mate sitting on the
	# title bar where it comes down, with another standing half a body past the spot. (missed_into
	# sends a mate up onto window 7 from 250, and says how far it was inside the one standing on the
	# floor as it came down there: 0 or less, it was not.)
	var missed_into := func(past: float, window_goes: bool) -> float:
		var going := _standing_brain(remix, settings, clock, conductor, 250.0, 3)
		var other := _standing_brain(remix, settings, clock, conductor, 250.0, 4)
		var up_there := _standing_brain(remix, settings, clock, conductor, 1400.0, 5)
		var mates: Array[MateBrain] = [going, other]
		for each: MateBrain in [going, other, up_there]:
			each.ledges = perches
		if not window_goes:
			var alone: Array[MateBrain] = [up_there]
			up_there.place(575.0, 300.0)  # (where the leaper comes down: half a height in from the window's left end)
			up_there.drop()
			_perch_run_mates(alone, perches, 3.0, func() -> bool: return false)
			up_there.sit()
			mates.append(up_there)
		going.sit()
		var set_off := going.climb_onto(7)
		other.place(float(going.get("_climb_x")) + past * 2.0 * MateCrowd.half_width(other), 900.0)
		other.wake()
		other.set("_state_duration", 30.0)  # (it stands there all the while)
		var leapt := set_off and _perch_run_mates(mates, perches, 15.0, func() -> bool:
			return going.state == MateBrain.State.FALL, true)
		if window_goes:
			DesktopInfo.fake = {"windows": [_window(8, Rect2i(1200, 300, 300, 600))]}
			perches.refresh_now()
		var inside := [NAN]
		var down_yet := func() -> bool:
			if going.state == MateBrain.State.FALL:
				return false
			inside[0] = MateCrowd.overlap(going, other)
			return true
		var came_down := leapt and _perch_run_mates(mates, perches, 5.0, down_yet, true)
		DesktopInfo.fake = {"windows": windows}
		perches.refresh_now()
		return inside[0] if came_down and going.foot_y == 900.0 else NAN
	var gone_into: float = missed_into.call(2.5, true)
	var knocked_into: float = missed_into.call(0.5, false)
	_check(gone_into <= 0.0 and knocked_into <= 0.0,
		"a leap that misses comes down beside the mates on the floor, not inside them: its window gone (%.1f px into the one standing where it came down), or knocked back by one sitting on the title bar where it comes down (%.1f px)" % [
			gone_into, knocked_into])

	# Caught by the mouse in mid-leap, above the title bar, the leap is over: carried, it bumps into the
	# mates on the floor as any carried mate does, and put down among them it bumps into them again,
	# rather than passing them for good. (caught_up sends a mate up onto window 7 from 250, with another
	# standing at the spot it leaps from, catches it once it is above the title bar, carries it down
	# beside the other and lets go, and says whether the crowd lets the two pass each other then.)
	var caught_up := func() -> String:
		var going := _standing_brain(remix, settings, clock, conductor, 250.0, 3)
		var other := _standing_brain(remix, settings, clock, conductor, 250.0, 4)
		var pair: Array[MateBrain] = [going, other]
		for each in pair:
			each.ledges = perches
		going.sit()
		var set_off := going.climb_onto(7)
		other.place(float(going.get("_climb_x")), 900.0)
		other.wake()
		other.set("_state_duration", 30.0)  # (it stands there all the while)
		var high := set_off and _perch_run_mates(pair, perches, 15.0, func() -> bool:
			return going.state == MateBrain.State.FALL and going.foot_y < 500.0, true)
		if not high:
			return "it did not leap"
		going.begin_drag()
		going.drag_to(going.foot_x, going.foot_y)
		var while_carried := MateCrowd.passing(going, other)
		going.drag_to(other.foot_x + MateCrowd.half_width(other), 900.0)
		_perch_run_mates(pair, perches, 0.2, func() -> bool: return false, true)
		going.end_drag()
		return "passing while carried %s, once put down %s (%s on %d)" % [while_carried, MateCrowd.passing(going, other),
			MateBrain.State.keys()[going.state], going.ledge_id()]
	var caught: String = caught_up.call()
	_check(caught.begins_with("passing while carried false, once put down false"),
		"caught in mid-leap and carried, it bumps into a mate on the floor again, and put down beside it, it does too (%s)" % caught)

	# A mate leaping up onto a window still bumps into any mate in the air, and into those up on
	# windows, as before: one thrown at it as it leaps, level with it, or one sitting on the title bar
	# where it comes down. (leapt_into sends a mate up onto window 7 from 250, with nobody in its way
	# on the floor, and says how far the two went into each other at most while the leaper was in the
	# air, level with the other: 0 or less, they kept apart; -INF, they never met.)
	var leapt_into := func(thrown: bool) -> float:
		var going := _standing_brain(remix, settings, clock, conductor, 250.0, 3)
		var other := _standing_brain(remix, settings, clock, conductor, 1400.0, 4)
		var pair: Array[MateBrain] = [going, other]
		var never := func() -> bool: return false
		for each in pair:
			each.ledges = perches
		if not thrown:
			other.place(575.0, 300.0)  # (where the leaper comes down: half a height in from the window's left end)
			other.drop()
			_perch_run_mates(pair, perches, 3.0, never, true)
			other.sit()
		going.sit()
		var leapt := going.climb_onto(7) and _perch_run_mates(pair, perches, 15.0, func() -> bool:
			return going.state == MateBrain.State.FALL, true)
		if thrown:
			other.place(going.foot_x + 160.0, going.foot_y)
			other.drop(-700.0, going.velocity().y)
		var deepest := [-INF]
		var watch := func() -> bool:
			if going.state == MateBrain.State.FALL and absf(going.foot_y - other.foot_y) < MateCrowd.BODY_HEIGHT * going.height:
				deepest[0] = maxf(deepest[0], MateCrowd.overlap(going, other))
			return false
		_perch_run_mates(pair, perches, 3.0, watch, true)
		return deepest[0] if leapt else NAN
	var into_thrown: float = leapt_into.call(true)
	var into_up_there: float = leapt_into.call(false)
	_check(into_thrown > -INF and into_thrown <= 0.0 and into_up_there > -INF and into_up_there <= 0.0,
		"but one leaping still bumps into a mate thrown at it (%.1f px into each other at most), and into one sitting up on the window where it comes down (%.1f px)" % [
			into_thrown, into_up_there])

	# Where there are no windows, it does just what it did before: the same random numbers, the same moves.
	var empty := Perches.new()
	DesktopInfo.fake = {"windows": []}
	empty.update(0.0, PackedInt64Array(), true)
	var alone := _standing_brain(remix, wandering, clock, conductor, 700.0, 5)
	var beside := _standing_brain(remix, wandering, clock, conductor, 700.0, 5)
	beside.ledges = empty
	var same := true
	for _i in range(60 * 120):
		_perch_now[0] += 1.0 / 60.0
		empty.update(1.0 / 60.0, PackedInt64Array(), false)
		alone.update(1.0 / 60.0)
		beside.update(1.0 / 60.0)
		same = same and alone.foot_x == beside.foot_x and alone.state == beside.state
	_check(same, "with no windows to perch on, a mate does exactly what it did without perching")

	# How often the windows are asked for: less while nobody needs them.
	var idle := Perches.new()
	for _i in range(60 * 6):
		idle.update(1.0 / 60.0, PackedInt64Array(), false)
	var busy := Perches.new()
	for _i in range(60 * 6):
		busy.update(1.0 / 60.0, PackedInt64Array(), true)
	_check(idle.polls <= 3 and busy.polls >= 6, "the windows are asked for every %d s while nobody is up on one or in the air (%d times in 6 s), every %d s otherwise (%d)" % [
		Perches.IDLE_POLL_SECONDS, idle.polls, Perches.POLL_SECONDS, busy.polls])

	# Hidden for a full-screen game, a mate has no windows looked at for it. Back when the game has
	# gone, it has them looked at again before its next frame, as the last ones seen had the game in
	# front of them, and it is still up on its window.
	var app := _quiet_app()
	var under := _window(7, Rect2i(500, 600, 900, 400))
	DesktopInfo.fake = {"windows": [under]}
	app.apply_perching()
	var stage := _stage_on_two_screens(app, 900.0)
	app.stages.append(stage)
	stage.brain.place(900.0, 300.0)
	stage.brain.drop()
	for _i in range(180):
		_perch_app_frame(app, 1.0 / 60.0)
	stage.brain.sit()
	var up_before := stage.brain.perched() and stage.brain.ledge_id() == 7
	DesktopInfo.fake = {"windows": [_window(99, Rect2i(0, 0, 1920, 1080)), under]}
	app.perches.refresh_now()  # (the windows asked for just before the game is noticed)
	app.settings.pause_for_fullscreen = true
	app.fullscreen = FullscreenWatch.new()
	app.fullscreen.covered = [Rect2i(0, 0, 1920, 1080)]
	app._apply_fullscreen()
	var polls := app.perches.polls
	for _i in range(150):
		_perch_app_frame(app, 0.2)  # (30 s, at 5 frames a second)
	_check(up_before and stage.paused and app.perches.polls == polls,
		"hidden for a full-screen game, a mate has no windows looked at for it (%d times in 30 s)" % [app.perches.polls - polls])
	DesktopInfo.fake = {"windows": [under]}
	app.fullscreen.covered = []
	app._apply_fullscreen()
	for _i in range(60):
		_perch_app_frame(app, 1.0 / 60.0)
	_check(not stage.paused and stage.brain.perched() and stage.brain.ledge_id() == 7,
		"back when the game has gone, it is still up on its window (%s, %s)" % [stage.brain.foot_x, stage.brain.foot_y])
	app.fullscreen.free()
	app.fullscreen = null
	stage.character.close()
	stage.window.free()
	app.library.close_all()
	app.free()

	_check(not Perches.supported(true), "inside a room there is nothing to perch on")
	DesktopInfo.fake = {}
	_check(not DesktopInfo.can_see_windows() and DesktopInfo.windows().is_empty() and not DesktopInfo.window_rect(7)["shown"],
		"without a screen (these tests) the windows cannot be seen, and none are listed")
	for each: Perches in [perches, empty, idle, busy]:
		each.free()
	library.close_all()


func _test_break_reminders() -> void:
	print("Break reminders")
	var fresh := BreakReminders.defaults()
	_check(not fresh["on"] and fresh["minutes"] == BreakReminders.DEFAULT_MINUTES and fresh["act"] == BreakReminders.ACT_HOP,
		"a buddy reminds no one until it is asked to")
	var checked: Dictionary = BreakReminders.checked({"on": true, "minutes": 7, "message": "  Up!  ", "act": 5})
	_check(checked["on"] and checked["minutes"] == BreakReminders.DEFAULT_MINUTES and checked["message"] == "Up!"
		and checked["act"] == BreakReminders.ACT_HOP and BreakReminders.checked("no") == null,
		"what is read back is made safe: %s" % [checked])
	_check(str(BreakReminders.checked({"message": "x".repeat(500)})["message"]).length() == BreakReminders.MOST_MESSAGE,
		"a message is kept short")
	_check(BreakReminders.message_for("kori") == Labels.text("break.message_kori") and BreakReminders.message_for("someone")
		== Labels.text("break.message") and BreakReminders.message_for("kori", "Stretch!") == "Stretch!",
		"a buddy that comes with the app says its own thing; any other the usual; and either can be told what to say")

	var settings := _quiet_settings()
	BreakReminders.change(settings, "Kori", {"on": true, "minutes": 20})
	_check(BreakReminders.settings_for(settings, "kori")["on"] and BreakReminders.settings_for(settings, "kori")["minutes"] == 20
		and not BreakReminders.settings_for(settings, "ember")["on"], "each buddy keeps its own reminder")
	var real_file := AppSettings.file_path
	AppSettings.file_path = SCRATCH.path_join("break_settings.json")
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	settings.persist = true
	settings.floor_height = 120.0
	settings.language = "ja"
	settings.save(true)
	var back := AppSettings.load_from_disk()
	_check(BreakReminders.settings_for(back, "kori")["minutes"] == 20 and is_equal_approx(back.floor_height, 120.0)
		and back.language == "ja" and not back.wander and back.collide and back.mingle,
		"the reminders, the floor, the language and the new switches are saved and read back")
	back.reset_to_defaults()
	_check(back.break_reminders.is_empty() and back.floor_height == 0.0 and back.language == "", "and reset")
	DirAccess.remove_absolute(AppSettings.file_path)
	AppSettings.file_path = real_file

	# What the mate does to catch the eye.
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var kori := library.load_character("kori")
	var brain := _standing_brain(kori, _quiet_settings(), clock, conductor, 800.0)
	var heard := []
	brain.happened.connect(func(what: String, _detail: String) -> void: heard.append(what))
	brain.sit()
	brain.remind(BreakReminders.ACT_HOP)
	_check(brain.state == MateBrain.State.IDLE and not heard.has("poke"), "a hop gets it up, and is not counted as a click")
	brain.remind(BreakReminders.ACT_DANCE)
	_check(brain.is_dancing(), "or it dances")
	brain.remind("action_skate_off")
	_check(brain.is_acting(), "or does one of its actions")
	brain.remind("dance_meltdown")
	_check(brain.is_dancing() and brain.current_move_name() == "Meltdown", "or one of its own dances")
	brain.remind("dance")
	_check(brain.is_dancing() and brain.current_move_name() == "Cool Moves",
		"even its plain \"dance\" (Cool Moves), which is not the short dance of the built-in moves")
	# Twiga, Kibo, Hana and Mochi, the newest buddies, have a message of their own too, and their
	# plain dance can be their reminder.
	for newer: Array in [["twiga", "break.message_twiga", "Happy Hooves"], ["kibo", "break.message_kibo", "Happy Claps"],
			["hana", "break.message_hana", "Peace Sign"], ["mochi", "break.message_mochi", "Paws Up"]]:
		var id: String = newer[0]
		var reminder := _standing_brain(library.load_character(id), _quiet_settings(), clock, conductor, 800.0)
		reminder.sit()
		reminder.remind("dance")
		_check(BreakReminders.message_for(id) == Labels.text(newer[1])
			and BreakReminders.message_for(id) != Labels.text("break.message") and reminder.is_dancing()
			and reminder.current_move_name() == newer[2],
			"%s says its own thing, and its plain \"dance\" (%s) can be its reminder" % [id, newer[2]])
	# So does every other buddy that comes with the app: a new one needs a "break.message_<id>"
	# label of its own (and the languages check then wants it in every translation).
	var bundled := PackedStringArray()
	var usual := PackedStringArray()
	for info: CharacterLibrary.CharacterInfo in library.available():
		if info.is_bundled():
			bundled.append(info.id)
			if BreakReminders.message_for(info.id) == Labels.text("break.message"):
				usual.append(info.id)
	_check(bundled.size() >= 16 and usual.is_empty(),
		"every buddy that comes with the app (%d) says its own thing; the usual message only: %s" % [bundled.size(), usual])
	library.close_all()

	# The dance a reminder starts can win an achievement (First Dance). The achievement's note
	# waits until the reminder has gone, instead of taking its place before it is read.
	var app := BuddyDesktopApp.new()
	app.library.scan()
	app.conductor = Conductor.new(app.clock)
	app.settings.persist = false
	app.settings.wander = false
	app.settings.auto_dance = false
	app.settings.auto_actions = false
	app.room = MateRoom.new()
	app.achievements = Achievements.new()
	app.achievements.persist = false
	app.achievements.read_list(Achievements.LIST_FILE)
	app.achievements.unlocked.connect(app._on_achievement_unlocked)
	var window := Window.new()
	var stage := MateStage.new()
	stage.setup(app, window, MateSettings.new("twiga"))
	app.stages.append(stage)
	stage._update_world()
	stage.brain.place(200.0, stage.brain.floor_y)
	var words := BreakReminders.message_for("twiga")
	stage.remind_break("Twiga", words, BreakReminders.ACT_DANCE, BreakReminders.NOTE_SECONDS)
	var shown := func() -> String: return str(stage.view.get("_note_text"))
	var first_dance := ""
	for d: Achievements.Definition in app.achievements.definitions:
		if d.id == "FIRST_DANCE":
			first_dance = d.shown_name()
	_check(stage.brain.is_dancing() and app.achievements.is_unlocked("FIRST_DANCE") and shown.call() == words
		and stage.reminding(), "a reminder's dance wins First Dance, and the reminder stays above the mate: \"%s\"" % shown.call())
	stage.view._process(6.0)
	stage._process(1.0 / 30.0)
	_check(stage.reminding() and shown.call() == words, "still there 6 s later, when an achievement's note would be gone")
	stage.view._process(BreakReminders.NOTE_SECONDS)
	stage._process(1.0 / 30.0)
	_check(first_dance != "" and shown.call() == first_dance and stage.view.announcing() and not stage.reminding(),
		"once the reminder has gone, the achievement's note shows: \"%s\"" % shown.call())
	stage.character.close()
	stage.free()
	window.free()
	app.room.free()
	app.library.close_all()
	app.free()


func _test_timers() -> void:
	print("Timers and focus sessions")
	# The lengths of a focus session, on the Settings page: made safe as they are read back, saved,
	# and reset.
	var lengths := AppSettings.new()
	lengths.persist = false
	_check(lengths.focus_minutes == Timers.DEFAULT_FOCUS and lengths.focus_break_minutes == Timers.DEFAULT_BREAK
		and Timers.FOCUS_MINUTES.has(Timers.DEFAULT_FOCUS) and Timers.BREAK_MINUTES.has(Timers.DEFAULT_BREAK)
		and Timers.DEFAULT_FOCUS == 25 and Timers.DEFAULT_BREAK == 5, "a focus session is 25 minutes of focus and 5-minute breaks to begin with")
	lengths.apply({"focus_minutes": 50, "focus_break_minutes": 10.0})
	var read := [lengths.focus_minutes, lengths.focus_break_minutes]
	lengths.apply({"focus_minutes": 7, "focus_break_minutes": "five"})
	lengths.apply({"focus_minutes": 61.0, "focus_break_minutes": null})
	_check(read == [50, 10] and lengths.focus_minutes == 50 and lengths.focus_break_minutes == 10,
		"the lengths are read back (10.0 too), and a length not offered, or not a number, is left alone: %s" % [read])
	var real_file := AppSettings.file_path
	AppSettings.file_path = SCRATCH.path_join("timer_settings.json")
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	lengths.persist = true
	lengths.save(true)
	var back := AppSettings.load_from_disk()
	_check(back.focus_minutes == 50 and back.focus_break_minutes == 10 and back.to_dict().has("focus_break_minutes"),
		"they are saved with the other settings and read back")
	back.reset_to_defaults()
	_check(back.focus_minutes == Timers.DEFAULT_FOCUS and back.focus_break_minutes == Timers.DEFAULT_BREAK, "and Reset to defaults puts them back")
	# The day's count of stretches of focus is kept with them (see Timers.focused_today), made safe as
	# it is read back, and not reset.
	lengths.focused_count = 3
	lengths.focused_day = "2026-11-30"
	lengths.save(true)
	var counted := AppSettings.load_from_disk()
	counted.reset_to_defaults()
	var kept_count := [counted.focused_count, counted.focused_day]
	counted.apply({"focused_count": "three", "focused_day": 20261130})
	var odd_kept := [counted.focused_count, counted.focused_day]
	counted.apply({"focused_count": -2, "focused_day": "the day after tomorrow"})
	_check(kept_count == [3, "2026-11-30"] and odd_kept == kept_count and counted.focused_count == 0
		and counted.focused_day == "2026-11-30" and AppSettings.new().focused_count == 0 and AppSettings.new().focused_day == "",
		"the day's count of stretches of focus is saved with them and read back, not reset, and made safe: %s" % [kept_count])
	DirAccess.remove_absolute(AppSettings.file_path)
	AppSettings.file_path = real_file
	_check(Timers.clock(0) == "0:00" and Timers.clock(59) == "0:59" and Timers.clock(61) == "1:01" and Timers.clock(1500) == "25:00"
		and Timers.clock(5400) == "90:00" and Timers.clock(-3) == "0:00", "times as a clock shows them")
	var unlabelled := PackedStringArray()
	for preset: Array in Timers.PRESETS:
		for key: String in ["menu.timer_%s" % preset[0], "timer.done_%s" % preset[0]]:
			if not Labels.DEFAULTS.has(key):
				unlabelled.append(key)
	_check(unlabelled.is_empty() and Timers.MINUTES[0] == 1 and Timers.MINUTES.has(60),
		"1 to 60 minutes, and every timer for something has its menu item and what it says: missing %s" % [unlabelled])

	# A mate on the desktop, with somebody at the computer.
	var app := _quiet_app()
	app.settings.auto_actions = false
	app.room = MateRoom.new()
	var window := Window.new()
	var stage := MateStage.new()
	stage.setup(app, window, MateSettings.new("kori"))
	app.stages.append(stage)
	stage._update_world()
	stage.brain.place(300.0, stage.brain.floor_y)
	stage.brain.wake()
	var brain := stage.brain
	var timers := app.mate_timers()
	var breaks := app.break_reminders()
	DesktopInfo.fake = {"input": 0.0}
	_check(timers != null and app.timers == timers and timers.get_parent() == app and app.mate_timers() == timers,
		"the app has its timers, once")
	var note_text := func() -> String: return str(stage.view.get("_note_text"))
	var note_title := func() -> String: return str(stage.view.get("_note_title"))
	var says := Labels.text("break.title", {"name": stage.character.display_name})

	# A plain timer, and its chip: part of the mate's picture, changing with the whole seconds shown.
	var bare := stage.view.picture()
	var countdown := timers.start(brain, 5)
	_check(timers.of(brain) == countdown and stage.view.timer == countdown and countdown.chip == "5:00"
		and countdown.phase == Timers.Phase.TIMER and not timers.ringing(brain) and not stage.view.announcing()
		and bare.looks_different(stage.view.picture()), "a 5-minute timer starts on the mate, with no fuss: its chip says 5:00, drawn at once")
	timers.tick(60.0)
	stage.view.set("_chip_drawn", countdown.serial)  # (as if drawn: nothing is drawn without a screen)
	var shown := stage.view.picture()
	timers.tick(0.4)
	var unchanged := not shown.looks_different(stage.view.picture())
	timers.tick(0.6)
	var waits := not shown.looks_different(stage.view.picture())
	OS.delay_msec(MateView.CHIP_WAIT_MS + 30)
	var late := stage.view.picture()
	_check(unchanged and waits and countdown.chip == "3:59" and late.late and shown.looks_different(late) and not late.lively
		and stage.view.shows_timer(), "the chip says something new with each whole second; that waits to be drawn along with the mate, and is drawn by itself after %d ms at most, never on every frame" % MateView.CHIP_WAIT_MS)
	var sub := _submenu_texts(stage, Labels.text("menu.timer"))
	timers.add_minutes(brain)
	var added := _submenu_texts(stage, Labels.text("menu.timer"))
	_check(sub == PackedStringArray(["3:59 left", "Add 5 minutes", "Cancel the timer"]) and added[0] == "8:59 left"
		and is_equal_approx(countdown.left, 539.0), "while it counts, Timer has the time left, Add 5 minutes and Cancel the timer: %s" % [sub])
	timers.stop(brain)
	_check(timers.of(brain) == null and stage.view.timer == null and not stage.view.shows_timer(), "Cancel the timer: it goes, and its chip")
	var texts := _menu_texts(stage)
	var idle := _submenu_texts(stage, Labels.text("menu.timer"))
	_check(texts.find("Timer") == texts.find("Remind me to take breaks") + 1 and idle == PackedStringArray(["1 minute",
		"3 minutes", "5 minutes", "10 minutes", "15 minutes", "20 minutes", "25 minutes", "30 minutes", "45 minutes", "60 minutes",
		"", "Tea (4 minutes)", "Pasta (10 minutes)", "Power nap (20 minutes)", "", "Focus session (25 + 5 minutes)"]),
		"Timer comes after Remind me to take breaks, with 1 minute to an hour, three timers for something and a focus session: %s" % [idle])

	# Counting is resting: a minute with a timer costs no more drawing than one without, as the chip
	# is drawn along with the mate's own frames. (The mate is woken before the second minute: awake for
	# two minutes, it might take a nap of its own, see MateBrain._choose_next.)
	for i in range(90):
		stage.view._process(1.0 / 30.0)
		stage._process(1.0 / 30.0)
	var plain := _timer_minute(stage, timers)
	brain.wake()
	timers.start(brain, 25)
	var counting := _timer_minute(stage, timers)
	print("        (a minute standing about: drawn %d times; with a timer counting down: %d, its chip changing %d times, %d drawings for the chip alone)"
		% [plain["redraws"], counting["redraws"], counting["chips"], counting["for_chip"]])
	_check(plain["busiest"] == 1 and counting["busiest"] == 1 and stage.activity() == 1
		and BuddyDesktopApp.choose_frame_rate(60, false, stage.activity(), false) == 30,
		"counting down, the mate still rests: the frame-rate governor sees activity %d, and draws 30 frames a second" % counting["busiest"])
	_check(counting["chips"] <= 61 and counting["chips"] >= 59 and counting["for_chip"] <= 2 and plain["for_chip"] == 0,
		"its chip says something new once a second (%d times in a minute), drawn along with the mate's own frames: %d of its %d drawings were for the chip alone"
			% [counting["chips"], counting["for_chip"], counting["redraws"]])
	stage.start_nap()
	var asleep := _timer_minute(stage, timers)
	_check(brain.state == MateBrain.State.SLEEP and asleep["busiest"] == 0
		and BuddyDesktopApp.choose_frame_rate(60, false, stage.activity(), false) == 15,
		"a mate asleep with a timer counting stays asleep, and the app rests as for any nap (activity %d)" % asleep["busiest"])
	brain.wake()

	# It rings: a dance, confetti and a note, and its menu starts with the answers.
	timers.start(brain, 1)
	for i in range(11):
		timers.tick(5.0)
	var waited := not timers.ringing(brain) and not stage.view.announcing() and timers.of(brain).chip == "0:05"
	timers.tick(5.0)
	var confetti := brain.particles.items.any(func(p: Particle) -> bool: return p.kind == Particle.Kind.CONFETTI)
	_check(waited and timers.ringing(brain) and stage.ringing() and stage.reminding() and note_text.call() == "Time's up!"
		and note_title.call() == says and brain.is_dancing() and confetti and not stage.view.shows_timer(),
		"after a minute it rings: \"%s\", a little dance and confetti (the chip waits under the note)" % note_text.call())
	texts = _menu_texts(stage)
	_check(texts[0] == "Stop the timer" and texts[1] == "Ring again in 5 minutes" and texts[2] == ""
		and not texts.has(Labels.text("menu.break_snooze", {"minutes": BreakReminders.SNOOZE_MINUTES}))
		and _submenu_texts(stage, Labels.text("menu.timer"))[0] == "1 minute",
		"its menu starts with Stop the timer and Ring again in 5 minutes, not a break reminder's: %s" % [texts.slice(0, 3)])
	# Not stopped, it rings again now and then while somebody is at the computer, then keeps quiet.
	stage.view._process(Timers.NOTE_SECONDS + 1.0)
	var quiet_chip := stage.view.shows_timer() and timers.of(brain).chip == Labels.text("timer.done")
	timers.tick(Timers.RING_EVERY - 1.0)
	var not_yet := not stage.view.announcing()
	timers.tick(1.0)
	_check(quiet_chip and not_yet and stage.ringing() and timers.of(brain).rings == 2 and note_text.call() == "Time's up!",
		"once its note has gone the chip says Time's up!, and a minute later it rings again")
	DesktopInfo.fake = {"input": 400.0}
	stage.view._process(Timers.NOTE_SECONDS)
	timers.tick(Timers.RING_EVERY + 5.0)
	var away_quiet := not stage.view.announcing() and timers.of(brain).rings == 2
	DesktopInfo.fake = {"input": 0.0}
	timers.tick(1.0)
	_check(away_quiet and stage.view.announcing() and timers.of(brain).rings == 3,
		"while nobody is at the computer it waits, and rings again as soon as somebody is back")
	for i in range(Timers.MOST_RINGS + 2):
		stage.view._process(Timers.NOTE_SECONDS)
		timers.tick(Timers.RING_EVERY)
	_check(timers.of(brain).rings == Timers.MOST_RINGS and not stage.view.announcing() and timers.ringing(brain)
		and timers.of(brain).chip == "Time's up!", "after %d rings it keeps quiet, its chip still saying Time's up!" % Timers.MOST_RINGS)
	timers.snooze(brain)
	_check(not timers.ringing(brain) and timers.of(brain).chip == "5:00" and timers.of(brain).phase == Timers.Phase.TIMER,
		"Ring again in 5 minutes: it counts 5 minutes down")
	for i in range(60):
		timers.tick(5.0)
	stage.set("_pressed", true)
	stage.call("_finish_press", true)
	_check(timers.of(brain) == null and stage.view.timer == null and not timers.ringing(brain) and not stage.reminding(),
		"a click on the mate stops the timer, and its note goes")
	_run_stage(stage, 4.0)

	# A timer for something says what is ready; a power nap has the mate nap too, until it rings.
	timers.start(brain, 4, "tea")
	for i in range(48):
		timers.tick(5.0)
	var tea: bool = note_text.call() == "Your tea is ready!"
	timers.stop(brain)
	_run_stage(stage, 4.0)
	timers.start(brain, 20, Timers.NAP)
	_run_stage(stage, 2.0)
	var napping := brain.state == MateBrain.State.SLEEP and stage.activity() == 0
	for i in range(240):
		timers.tick(5.0)
	_check(tea and napping and brain.state != MateBrain.State.SLEEP and note_text.call() == "Nap's over! Rise and shine.",
		"a tea timer says the tea is ready; on a power nap the mate naps too, and wakes up as it rings")
	timers.stop(brain)
	_run_stage(stage, 4.0)

	# Stepping aside for a full-screen game, it rings once the mate is back; hiding in a game of hide
	# and seek, the game ends so that it can be seen.
	timers.start(brain, 1)
	stage.paused = true
	for i in range(14):
		timers.tick(5.0)
	var held := not timers.ringing(brain) and not stage.view.announcing() and timers.of(brain).left == 0.0
	stage.paused = false
	timers.tick(1.0)
	_check(held and timers.ringing(brain) and stage.view.announcing(), "a timer due while its mate steps aside for a full-screen game rings once it is back")
	timers.stop(brain)
	_run_stage(stage, 4.0)
	timers.start(brain, 1)
	app.hide_and_seek = HideAndSeek.new(HideAndSeek.Mode.PLAYER, brain)
	brain.hide_away()
	var hid := brain.hidden
	for i in range(12):
		timers.tick(5.0)
	_check(hid and app.hide_and_seek == null and not brain.hidden and timers.ringing(brain) and stage.view.announcing(),
		"one due while its mate hides in hide and seek ends the game, and the mate comes out to ring")
	timers.stop(brain)
	_run_stage(stage, 4.0)

	# A focus session: focus, then the mate calls a break (in its buddy's own words), then it calls the
	# player back, and the next stretch starts when they say so. Meanwhile the break reminders wait.
	BreakReminders.change(app.settings, "kori", {"on": true, "minutes": 15})
	breaks.restart("kori")
	var focus := timers.start_focus(brain)
	texts = _menu_texts(stage)
	_check(focus.phase == Timers.Phase.FOCUS and focus.chip == "Focus 25:00" and note_text.call() == "Let's focus for 25 minutes!"
		and timers.focusing() and not timers.ringing(brain) and stage.ringing() and texts[0] != "Stop the timer"
		and texts[0] != "5 more minutes of focus" and not texts.has(Labels.text("menu.break_snooze", {"minutes": BreakReminders.SNOOZE_MINUTES})),
		"a focus session starts with 25 minutes of focus, and a word from the mate (its menu offering no answers): %s" % [texts.slice(0, 2)])
	stage.view._process(Timers.START_SECONDS + 1.0)
	var reminded := false
	for i in range(299):
		timers.tick(5.0)
		breaks.tick(5.0)
		reminded = reminded or stage.view.announcing()
	_check(not reminded and focus.chip == "Focus 0:05" and absf(breaks.seconds_left("kori") - 15 * 60.0) < 1.0,
		"25 minutes of focus, and the break reminder (every 15 minutes) waits: it has not counted (%d s left)" % breaks.seconds_left("kori"))
	timers.tick(5.0)
	confetti = brain.particles.items.any(func(p: Particle) -> bool: return p.kind == Particle.Kind.CONFETTI)
	_check(focus.phase == Timers.Phase.BREAK and note_title.call() == "Break time: 5 minutes"
		and note_text.call() == BreakReminders.message_for("kori") and timers.focused_today() == 1 and timers.ringing(brain) and confetti
		and focus.chip == "Break 5:00", "then the mate calls a 5-minute break, in Kori's own words, with confetti: \"%s\"" % note_text.call())
	texts = _menu_texts(stage)
	_check(texts[0] == "5 more minutes of focus" and texts[1] == "End the focus session",
		"its menu starts with 5 more minutes of focus and End the focus session: %s" % [texts.slice(0, 2)])
	timers.snooze(brain)
	var more := focus.phase == Timers.Phase.FOCUS and focus.chip == "Focus 5:00"
	for i in range(60):
		timers.tick(5.0)
	_check(more and focus.phase == Timers.Phase.BREAK and timers.focused_today() == 1,
		"5 more minutes of focus, then the break, the stretch of focus not counted twice")
	stage.view._process(Timers.NOTE_SECONDS + 1.0)
	for i in range(59):
		timers.tick(5.0)
		breaks.tick(5.0)
	var breaking := focus.phase == Timers.Phase.BREAK and focus.chip == "Break 0:05" and not timers.ringing(brain)
	timers.tick(5.0)
	_check(breaking and focus.phase == Timers.Phase.READY and note_text.call() == Labels.text("timer.break_over")
		and focus.chip == "Ready?" and timers.ringing(brain) and not timers.focusing(),
		"after the break it calls the player back: \"%s\"" % note_text.call())
	texts = _menu_texts(stage)
	var ready_sub := _submenu_texts(stage, Labels.text("menu.timer"))
	breaks.tick(5.0)
	_check(texts[0] == "Start the next focus session" and texts[1] == "End the focus session"
		and ready_sub == PackedStringArray(["Start the next focus session", "End the focus session", "", "Focus sessions today: 1"])
		and breaks.seconds_left("kori") < 15 * 60.0 - 1.0,
		"it waits for the player, its menu starting with Start the next focus session, and the break reminders count again: %s" % [ready_sub])
	stage.set("_pressed", true)
	stage.call("_finish_press", true)
	_check(focus.phase == Timers.Phase.FOCUS and is_equal_approx(focus.left, 25 * 60.0) and note_text.call() == "Let's focus for 25 minutes!"
		and _submenu_texts(stage, Labels.text("menu.timer")) == PackedStringArray(["Focus: 25:00 left", "Take the break now",
			"End the focus session", "", "Focus sessions today: 1"]), "a click on it starts the next stretch of focus")
	timers.skip(brain)
	_check(focus.phase == Timers.Phase.BREAK and timers.focused_today() == 1 and _submenu_texts(stage, Labels.text("menu.timer"))[1] == "Start focusing now",
		"Take the break now: the break starts, and that stretch is not counted")
	DesktopInfo.fake = {"input": 120.0}
	stage.view._process(Timers.NOTE_SECONDS + 1.0)
	for i in range(60):
		timers.tick(5.0)
	var waiting := focus.phase == Timers.Phase.READY and focus.calling and not stage.view.announcing()
	DesktopInfo.fake = {"input": 0.0}
	timers.tick(1.0)
	_check(waiting and not focus.calling and note_text.call() == Labels.text("timer.break_over"),
		"away from the computer when the break ends, it calls only once somebody is back")
	timers.skip(brain)
	stage.view._process(Timers.START_SECONDS + 1.0)
	timers.tick(5.0)
	timers.tick(Timers.SLEPT_SECONDS + 60.0)
	_check(focus.phase == Timers.Phase.READY and stage.view.announcing() and note_text.call() == Labels.text("timer.break_over"),
		"the computer asleep during focus: that was a break, and the session waits for the player")

	# One focus session at a time; a timer on another mate meanwhile; mates that go take theirs.
	var other_window := Window.new()
	var other := MateStage.new()
	other.setup(app, other_window, MateSettings.new("ember"))
	app.stages.append(other)
	other._update_world()
	other.brain.place(900.0, other.brain.floor_y)
	other.brain.wake()
	timers.start_focus(other.brain)
	_check(timers.of(brain) == null and stage.view.timer == null and timers.of(other.brain).phase == Timers.Phase.FOCUS,
		"one focus session at a time: starting one on another mate ends the first")
	timers.start(brain, 3)
	_check(timers.countdowns.size() == 2 and timers.focusing(), "a timer counts on one mate while another has the focus session")
	app.stages.erase(other)
	timers.tick(1.0)
	_check(timers.countdowns.size() == 1 and timers.of(brain) != null and not timers.focusing(), "a mate that goes takes its countdown with it")

	# A power nap goes with its timer: Add 5 minutes has the mate sleep on (the same nap, not another
	# one counted), until the timer wakes it as it rings; Cancel the timer wakes it, unless it has been
	# put to bed, or to sleep again, since.
	timers.stop(brain)
	_run_stage(stage, 4.0)
	var naps := app.achievements.value("naps")
	var nap := timers.start(brain, 20, Timers.NAP)
	_run_stage(stage, 1.0)
	timers.add_minutes(brain)
	var one_nap := app.achievements.value("naps") == naps + 1
	var slept := 0
	while brain.state == MateBrain.State.SLEEP and slept < 1600:
		for i in range(10):
			brain.update(0.1)  # (a second of the mate's own time: it takes a tenth at most at once)
		timers.tick(1.0)
		slept += 1
	_check(one_nap and slept == 1500 and nap.ringing and nap.left == 0.0,
		"Add 5 minutes on a power nap: the mate naps on, the same nap, and wakes as the timer rings after 25 minutes (it woke after %d s)" % slept)
	timers.stop(brain)
	_run_stage(stage, 4.0)
	timers.start(brain, 20, Timers.NAP)
	_run_stage(stage, 2.0)
	var dozed := brain.state == MateBrain.State.SLEEP
	timers.stop(brain)
	var woken := brain.state != MateBrain.State.SLEEP
	_run_stage(stage, 2.0)
	timers.start(brain, 20, Timers.NAP)
	_run_stage(stage, 1.0)
	brain.go_to_bed()
	_run_stage(stage, 1.0)
	timers.stop(brain)
	var stays_in_bed := brain.in_bed()
	brain.wake()
	_run_stage(stage, 2.0)
	timers.start(brain, 20, Timers.NAP)
	_run_stage(stage, 1.0)
	brain.wake()
	brain.sleep(30.0)
	timers.stop(brain)
	var sleeps_on := brain.state == MateBrain.State.SLEEP
	brain.wake()
	_run_stage(stage, 2.0)
	_check(dozed and woken and stays_in_bed and sleeps_on,
		"Cancel the timer on a power nap wakes the mate; one put to bed since, or to sleep again, sleeps on")

	# On a phone or the web the app does not run at all while it is out of sight, so a long wait
	# between two counts is time that went by: a stretch of focus goes on through it, or is counted
	# and its break called, a break over too calling the player back. On a computer that long a wait
	# is the computer asleep: a break, and the session waits for the player.
	DesktopInfo.fake = {"input": 0.0}
	timers.stops_out_of_sight = true
	var today := timers.focused_today()
	var away := timers.start_focus(brain)
	stage.view._process(Timers.START_SECONDS + 1.0)
	timers.tick(10.0 * 60.0)
	var focusing_on := away.phase == Timers.Phase.FOCUS and away.chip == "Focus 15:00"
	timers.stops_out_of_sight = false
	timers.tick(10.0 * 60.0)
	_check(focusing_on and away.phase == Timers.Phase.READY and timers.focused_today() == today,
		"on a phone, 10 minutes out of sight in a stretch of focus are 10 minutes of it; on a computer, a wait that long is the computer asleep, a break")
	timers.stops_out_of_sight = true
	timers.skip(brain)
	stage.view._process(Timers.START_SECONDS + 1.0)
	brain.particles.items.clear()
	timers.tick(26.0 * 60.0)
	confetti = brain.particles.items.any(func(p: Particle) -> bool: return p.kind == Particle.Kind.CONFETTI)
	_check(away.phase == Timers.Phase.BREAK and away.chip == "Break 4:00" and timers.focused_today() == today + 1
		and note_title.call() == "Break time: 5 minutes" and note_text.call() == BreakReminders.message_for("kori") and confetti,
		"26 minutes out of sight in 25 minutes of focus: the stretch is counted and the break called, its first minute gone (%s)" % away.chip)
	timers.skip(brain)
	stage.view._process(Timers.START_SECONDS + 1.0)
	timers.tick(40.0 * 60.0)
	_check(away.phase == Timers.Phase.READY and timers.focused_today() == today + 2 and note_text.call() == Labels.text("timer.break_over")
		and timers.ringing(brain), "40 minutes out of sight: that stretch is counted too, and with its break over the mate calls the player back")
	timers.stops_out_of_sight = false

	# The day's count of stretches of focus is kept with the settings: a new Timers with the same
	# settings (as after a restart) has it on the same day, and another day starts from 0.
	var restarted := Timers.new()
	restarted.app = app
	var same_day := restarted.focused_today() == today + 2 and app.settings.focused_count == today + 2
	app.settings.focused_day = "2001-01-01"
	var next_day := restarted.focused_today() == 0
	timers.skip(brain)
	for i in range(300):
		timers.tick(5.0)
	_check(same_day and next_day and timers.focused_today() == 1 and restarted.focused_today() == 1
		and app.settings.focused_day == Time.get_date_string_from_system(),
		"a restart keeps the day's count of stretches of focus (%d), and on another day it starts again from 0" % (today + 2))
	restarted.free()
	timers.stop(brain)
	_run_stage(stage, 4.0)

	# The settings saved at the end of a stretch of focus are passed on, as after any change
	# (AppSettings.changed: BuddyDesktopApp.apply_settings), and the app asks again which mates are in
	# a full-screen game's way. A mate stepped aside for a game on the other screen stays aside, with its
	# window off the screen, as the main window's is where it cannot be minimised.
	# What this reaches: the app deciding by MateStage.screen_rect() while the window is off the screen.
	# What it cannot: the main window. This app is not in the scene tree, so the stage has a window of
	# its own, which set_paused hides, and its move off the screen is made here by hand, after
	# set_paused: how and when set_paused moves the main window is not run. The desktop tour does that,
	# with the app's real main window (_aside_for_games in tests/desktop/desktop_tour.gd).
	var games := _quiet_app()
	games.settings.changed.connect(games.apply_settings)  # (as BuddyDesktopApp._watch_settings has it)
	var aside := _stage_on_two_screens(games, 600.0)
	var focuser := _stage_on_two_screens(games, 2500.0)
	games.stages.append_array([aside, focuser])
	for i in range(60):
		focuser._process(1.0 / 60.0)  # (it lands on the right-hand screen)
	games.settings.pause_for_fullscreen = true
	games.fullscreen = FullscreenWatch.new()
	games.fullscreen.covered = [Rect2i(0, 0, 1920, 1080)]
	games._apply_fullscreen()
	var in_the_way := aside.screen_rect()
	aside.window.size = Vector2i.ONE  # (as set_paused moves the main window off the screen)
	aside.window.position = Vector2i(-20000, -20000)
	var stretch := games.mate_timers().start_focus(focuser.brain)
	stretch.left = 1.0
	games.timers.tick(2.0)
	_check(aside.paused and not focuser.paused and stretch.phase == Timers.Phase.BREAK and games.timers.focused_today() == 1
		and aside.screen_rect() == in_the_way,
		"a stretch of focus ends, and the settings are saved and passed on: a mate stepped aside for a full-screen game stays aside, its window off the screen as the main window's is")
	games.fullscreen.covered = []
	games._apply_fullscreen()
	_check(not aside.paused and aside.screen_rect() == in_the_way and Rect2i(aside.window.position, aside.window.size) == in_the_way,
		"and once the game has gone it is back where it was: %s" % aside.screen_rect())
	games.timers.stop_all()
	games.fullscreen.free()
	games.fullscreen = null
	for each: MateStage in [aside, focuser]:
		each.window.free()
	games.library.close_all()
	games.free()

	# The main window's mate removed (BuddyDesktopApp.remove_mate: the last mate moves into the main
	# window, which cannot close): the note of a ring on the mate that went does not stay behind, and
	# the mate that moves in brings its own along, ring, waiting notes and all.
	var main := _timer_stage(app, "kori", 500.0)
	var mover := _timer_stage(app, "ember", 700.0)
	var ringer := _timer_stage(app, "hana", 900.0)
	timers.start(main.brain, 1)
	for i in range(12):
		timers.tick(5.0)
	main.announce("Achievement unlocked", "Waiting")
	var main_rang := main.ringing() and main.view.announcing() and (main.get("_waiting_notes") as Array).size() == 1
	var moved_in := mover.brain
	_move_into_main_window(app, main, mover)
	_check(main_rang and main.brain == moved_in and not main.view.announcing() and not main.ringing() and not main.reminding()
		and (main.get("_waiting_notes") as Array).is_empty() and not timers.ringing(main.brain),
		"the main window's mate removed while it rings: the mate that moves in shows no note of the ring that went")
	timers.start(ringer.brain, 1)
	for i in range(12):
		timers.tick(5.0)
	ringer.view._process(3.0)
	ringer.announce("Achievement unlocked", "Waiting")
	var left := float(ringer.view.get("_note_left"))
	_move_into_main_window(app, main, ringer)
	_check(main.ringing() and timers.ringing(main.brain) and str(main.view.get("_note_text")) == "Time's up!"
		and str(main.view.get("_note_title")) == Labels.text("break.title", {"name": ringer.character.display_name})
		and is_equal_approx(float(main.view.get("_note_left")), left) and is_equal_approx(float(main.view.get("_note_age")), 3.0)
		and (main.get("_waiting_notes") as Array).size() == 1 and _menu_texts(main)[0] == "Stop the timer",
		"a mate that rings brings its note into the main window, as far on as it was, with the notes waiting after it")
	timers.stop(main.brain)
	for each: MateStage in [main, mover, ringer]:
		app.stages.erase(each)
		each.window.free()
		each.free()

	# The timer's chip sits above the mate's hat, however tall the hat, and inside its window: worked
	# out as TimerChip.draw does, against the hat's shapes as they are drawn, on a mate in a window of
	# its own on the desktop.
	var desk_app := _quiet_app()
	var desk := _stage_on_two_screens(desk_app, 600.0)
	desk_app.stages.append(desk)
	var desk_timer := desk_app.mate_timers().start(desk.brain, 5)
	var covered := PackedStringArray()
	for hat: String in ["chef", "top_hat", "witch", "party", "santa"]:
		desk.set_hat(hat)
		for i in range(3):
			desk._process(1.0 / 60.0)
		var window_box := Rect2(Vector2.ZERO, Vector2(desk.window.size))
		var chip := TimerChip.box(desk_timer, desk.view.chip_point(), desk.view.character_height, window_box.size)
		var hat_box := _drawn_hat_box(desk.view)
		if not desk.view.shows_timer() or hat_box.size.y <= 0.0 or chip.intersects(hat_box) or not window_box.encloses(chip):
			covered.append("%s: chip %s, hat %s, window %s" % [hat, chip, hat_box, window_box.size])
	_check(covered.is_empty(), "the chip is above the mate's hat, inside its window, in every tall hat: %s" % [covered])
	desk.window.free()
	desk_app.library.close_all()
	desk_app.free()

	# A chip is drawn from what is kept of it for its wording and size, moved to where it goes:
	# exactly the shapes worked out afresh there. One kept chip does for every time with as many
	# figures; at most KEPT_CHIPS are kept, the one kept longest let go of first.
	var kinds: Array[Timers.Countdown] = []
	for kind: Array in [[Timers.Phase.TIMER, "24:59", false], [Timers.Phase.TIMER, "Time's up!", true],
			[Timers.Phase.FOCUS, "Focus 9:59", false], [Timers.Phase.BREAK, "Break 4:59", true], [Timers.Phase.READY, "Ready?", false]]:
		var each := Timers.Countdown.new()
		each.phase = kind[0]
		each.chip = kind[1]
		each.ringing = kind[2]
		kinds.append(each)
	var differ := PackedStringArray()
	var room := Vector2(640.0, 480.0)
	for each in kinds:
		for h: float in [60.0, 150.0, 260.0]:
			var size := TimerChip.text_size(h)
			for at: Vector2 in [Vector2(320.0, 240.0), Vector2(1.0, 3.0), Vector2(700.0, 900.0), Vector2(200.5, 100.25)]:
				var box := TimerChip.box(each, at, h, room)
				var copy := ShapeBatch.new()
				copy.add_batch(TimerChip.kept(each, size).shapes, Transform2D(0.0, box.position))
				var fresh := TimerChip.work_out(each, size, box.position).shapes
				var close := copy.vertices.size() == fresh.vertices.size() and Rect2(Vector2.ZERO, room).encloses(box)
				for i in range(mini(copy.vertices.size(), fresh.vertices.size())):
					close = close and copy.vertices[i].is_equal_approx(fresh.vertices[i])
				if not close or copy.colors != fresh.colors or copy.indices != fresh.indices or copy.shapes != fresh.shapes:
					differ.append("%s, %d tall, at %s" % [each.chip, h, at])
	var later := Timers.Countdown.new()
	later.chip = "13:07"
	var once := TimerChip.kept(kinds[0], 13) == TimerChip.kept(later, 13) and TimerChip.kept(kinds[0], 13) != TimerChip.kept(kinds[0], 14) \
		and TimerChip.kept(kinds[0], 13) != TimerChip.kept(kinds[2], 13)
	var made := []
	var odd: Array[Timers.Countdown] = []
	for i in range(TimerChip.KEPT_CHIPS + 3):
		var each := Timers.Countdown.new()
		each.chip = "x".repeat(i + 1)
		odd.append(each)
		made.append(TimerChip.kept(each, 11))
	var latest_kept := TimerChip._kept.size() == TimerChip.KEPT_CHIPS
	for i in range(3, TimerChip.KEPT_CHIPS + 3):
		latest_kept = latest_kept and TimerChip.kept(odd[i], 11) == made[i]
	_check(differ.is_empty() and once and latest_kept and TimerChip.kept(odd[0], 11) != made[0],
		"a chip is drawn from what is kept of it for its wording and size, exactly as if worked out afresh, and %d at most are kept, the oldest let go of first: %s"
			% [TimerChip.KEPT_CHIPS, differ])

	# A build without timers: no menu, no service, and what counted stops.
	var original := BuddyConfig.current()
	BuddyConfig.use(_build_without(["timers"]))
	var without := _menu_texts(stage)
	var none := app.mate_timers() == null and app.timers == null
	BuddyConfig.use(original)
	_check(none and stage.view.timer == null and not without.has("Timer") and not without.has("1 minute"),
		"a build without timers has no Timer menu and no timers, and one counting stops")
	_check(app.mate_timers() != null and _menu_texts(stage).has("Timer"), "and with them again, the menu has Timer")
	DesktopInfo.fake = {}
	app.timers.stop_all()
	for each in [stage, other]:
		each.character.close()
		each.free()
	window.free()
	other_window.free()
	app.room.free()
	app.library.close_all()
	app.free()


## Runs [param stage] for [param seconds] at 30 frames a second (its note counting down too).
func _run_stage(stage: MateStage, seconds: float) -> void:
	for i in range(roundi(seconds * 30.0)):
		stage.view._process(1.0 / 30.0)
		stage._process(1.0 / 30.0)


## A minute of [param stage]'s mate at 30 frames a second, with [param timers] counting once a second
## as the app's own timer does (out of step with the mate's own frames): how often the mate was
## drawn ("redraws"), how many of those were for its timer's chip alone ("for_chip"), how busy it
## was at most for the frame-rate governor ([method MateStage.activity]), and how often its chip
## said something new ("chips").
func _timer_minute(stage: MateStage, timers: Timers) -> Dictionary:
	var drawn := stage.redraw_count
	var busiest := -1
	var changes := 0
	var for_chip := 0
	var last := -1
	for frame in range(60 * 30):
		if frame % 30 == 16:
			timers.tick(1.0)
		var before: MatePicture = stage.get("_shown")
		var count := stage.redraw_count
		stage.view._process(1.0 / 30.0)
		stage._process(1.0 / 30.0)
		if stage.redraw_count > count:
			# (Nothing is drawn without a screen: the chip it would have drawn is noted as drawn.)
			stage.view.set("_chip_drawn", stage.view.timer.serial if stage.view.shows_timer() else -1)
			var now: MatePicture = stage.get("_shown")
			if before != null and now != null:
				# Drawn for the chip alone if, the chip apart, nothing would have looked different.
				var chip_apart := MatePicture.new()
				chip_apart.lively = now.lively
				chip_apart.key = now.key
				chip_apart.whole = now.whole
				chip_apart.parts = now.parts
				chip_apart.soon = before.soon
				if not before.looks_different(chip_apart):
					for_chip += 1
		busiest = maxi(busiest, stage.activity())
		var chip := stage.view.timer.serial if stage.view.shows_timer() else -1
		if chip != last and chip >= 0:
			changes += 1
		last = chip
	return {"redraws": stage.redraw_count - drawn, "for_chip": for_chip, "busiest": busiest, "chips": changes}


## A mate of [param id] in [param app]'s room, set up as [method _test_timers]' own mate is: in a
## window of its own, awake, standing at [param x].
func _timer_stage(app: BuddyDesktopApp, id: String, x: float) -> MateStage:
	var stage := MateStage.new()
	stage.setup(app, Window.new(), MateSettings.new(id))
	app.stages.append(stage)
	stage._update_world()
	stage.brain.place(x, stage.brain.floor_y)
	stage.brain.wake()
	return stage


## What [method BuddyDesktopApp.remove_mate] does when the mate in the main window goes (the main
## window cannot close while the app runs): [param last] moves into [param main]'s window, its
## timer's chip and all, and lets go of its own.
func _move_into_main_window(app: BuddyDesktopApp, main: MateStage, last: MateStage) -> void:
	if app.timers != null:
		app.timers.drop(main.brain)
	main.take_over_from(last)
	main.view.fishing = last.view.fishing
	main.view.timer = last.view.timer
	app.stages.erase(last)
	last.brain = null


## The box round [param view]'s hat as it is drawn now (the shapes [method MateView._draw] adds for
## it), in the window's pixels: empty with no hat.
func _drawn_hat_box(view: MateView) -> Rect2:
	var shapes: ShapeBatch = view.get("_shapes")
	shapes.clear()
	view.call("_add_hat", view.character_height, view.feet_in_window(), view.current_frame())
	var box := Rect2()
	if not shapes.vertices.is_empty():
		box = Rect2(shapes.vertices[0], Vector2.ZERO)
		for corner in shapes.vertices:
			box = box.expand(corner)
	shapes.clear()
	return box


func _test_languages() -> void:
	print("Languages")
	var codes := []
	for entry: Array in Labels.languages():
		codes.append(entry[0])
	var names := []
	for entry: Array in Labels.languages():
		names.append(entry[1])
	_check(codes == ["en", "de", "es", "fr", "ja", "ko", "zh_CN", "zh_TW"]
		and names == ["English", "Deutsch", "Español", "Français", "日本語", "한국어", "简体中文", "繁體中文"],
		"every language, each named in itself: %s" % [names])
	var wanted := {
		"ja_JP": "ja", "zh_CN": "zh_CN", "zh": "zh_CN", "zh_SG": "zh_CN", "zh_Hans_SG": "zh_CN", "zh_Hans_HK": "zh_CN",
		"zh-Hans": "zh_CN", "zh_TW": "zh_TW", "zh_HK": "zh_TW", "zh_MO": "zh_TW", "zh_Hant": "zh_TW", "zh-Hant-TW": "zh_TW",
		"zh_Hant_HK": "zh_TW", "zh_hant": "zh_TW", "zh_Hant_CN": "zh_TW", "ko_KR": "ko", "ko": "ko", "de_DE": "de", "de_AT": "de",
		"de_CH": "de", "es_ES": "es", "es_MX": "es", "es_419": "es", "es-419": "es", "fr_FR": "fr", "fr_CA": "fr", "fr_BE": "fr",
		"sr_Latn_RS": "en", "pt_BR": "en", "it_IT": "en", "": "en",
	}
	var picked_wrong := PackedStringArray()
	for locale: String in wanted.keys():
		if Labels.best_language(locale) != wanted[locale]:
			picked_wrong.append("%s gave %s" % [locale, Labels.best_language(locale)])
	_check(picked_wrong.is_empty(), "the computer's language picks the translation that fits it, Chinese by its script or region: %s" % [picked_wrong])
	var android := {"zh_TW_#Hant": "zh_TW", "zh_HK_#Hant": "zh_TW", "zh_CN_#Hans": "zh_CN", "zh_SG_#Hans": "zh_CN"}
	var android_wrong := PackedStringArray()
	for locale: String in android.keys():
		if Labels.best_language(locale) != android[locale]:
			android_wrong.append("%s gave %s" % [locale, Labels.best_language(locale)])
	_check(android_wrong.is_empty(), "the script decides where there is one, as Android writes it too (zh_TW_#Hant): %s" % [android_wrong])
	_check(Labels.steam_locale("schinese") == "zh_CN" and Labels.steam_locale("japanese") == "ja"
		and Labels.steam_locale("klingon") == "", "Steam's language names")
	var steam_wrong := PackedStringArray()
	for steam_name: String in {"tchinese": "zh_TW", "koreana": "ko", "german": "de", "spanish": "es", "latam": "es",
			"french": "fr", "schinese": "zh_CN", "japanese": "ja"}.keys():
		var got := Labels.best_language(Labels.steam_locale(steam_name))
		var expected: String = {"tchinese": "zh_TW", "koreana": "ko", "german": "de", "spanish": "es", "latam": "es",
			"french": "fr", "schinese": "zh_CN", "japanese": "ja"}[steam_name]
		if got != expected:
			steam_wrong.append("%s gave %s" % [steam_name, got])
	_check(steam_wrong.is_empty(), "and each of Steam's languages the app has gets its translation: %s" % [steam_wrong])
	_check(Labels._parse_translation("// a note\n// another\n{\"a\": \"b\"}") is Dictionary
		and Labels._parse_translation("// a note\n{\n  \"a\": \"b\", // after\n}") is Dictionary,
		"a translation file is read quickly as plain JSON after its comments, and a hand-edited one with comments or a comma left over still reads")
	_check(Labels.resolve("ja") == "ja" and Labels.resolve("xx") == Labels.resolve(""), "a choice the app has is used as it is")
	_check(Labels.best_of(PackedStringArray(["it_IT", "ja_JP"])) == "ja" and Labels.best_of(PackedStringArray(["it", "en_GB", "ja"])) == "en"
		and Labels.best_of(PackedStringArray(["pt_BR", "zh-Hans-CN"])) == "zh_CN" and Labels.best_of(PackedStringArray(["nl", "sv_SE"])) == "en"
		and Labels.best_of(PackedStringArray(["zh_HK", "ja"])) == "zh_TW" and Labels.best_of(PackedStringArray(["nl_BE", "fr_BE"])) == "fr"
		and Labels.best_of(PackedStringArray(["", "ja"])) == "ja" and Labels.best_of(PackedStringArray()) == "en",
		"of the user's languages, the first the app has (Italian then Japanese gives Japanese; English counts too)")
	var from_list := Labels.resolve("", PackedStringArray(["it_IT", "ja_JP"]))
	var english_first := Labels.resolve("", PackedStringArray(["it", "en_GB", "ja"]))
	_check(from_list == "ja" and english_first == "en" and Labels.resolve("ja", PackedStringArray(["fr"])) == "ja"
		and Labels.resolve("", PackedStringArray()) == Labels.best_language(OS.get_locale()),
		"with no language chosen, the app goes by the user's list (%s, %s)" % [from_list, english_first])
	var draws_cjk_was := Labels.draws_cjk
	Labels.draws_cjk = false
	var on_the_web := [Labels.best_of(PackedStringArray(["ko_KR"])), Labels.best_of(PackedStringArray(["zh_TW", "de_DE"])),
		Labels.best_of(PackedStringArray(["ja_JP", "zh_CN", "fr_FR"])), Labels.resolve("", PackedStringArray(["zh-Hant-HK"])),
		Labels.resolve("ko", PackedStringArray(["ko_KR"])), Labels.best_of(PackedStringArray(["es_MX"]))]
	Labels.draws_cjk = draws_cjk_was
	_check(on_the_web == ["en", "de", "fr", "en", "ko", "es"] and draws_cjk_was != OS.has_feature("web")
		and Labels.best_of(PackedStringArray(["ko_KR"])) == "ko",
		"in the web build, which cannot draw them, Chinese, Japanese and Korean are never picked by themselves, only chosen: %s" % [on_the_web])

	Labels.use_language("ja")
	var ja := Labels.read_translation("ja")
	_check(Labels.language() == "ja" and Labels.text("menu.quit") == ja["menu.quit"] and Labels.text("menu.quit") != "Quit"
		and TranslationServer.get_locale().begins_with("ja"), "in Japanese, the labels are Japanese")
	_check(Labels.text("menu.tempo_bpm", {"bpm": 100}).contains("100") and Labels.move_name(Moves.find("moonwalk")) == ja["move.moonwalk"]
		and Routine.all()[0].display_name == ja["routine.disco_fever"], "with the values filled in, and the moves and routines too")
	var first: Achievements.Definition = Achievements.load_all().definitions[0]
	_check(first.shown_name() == ja["achievement.%s.name" % first.id] and first.shown_name() != first.name, "and the achievements")
	Labels.set_overrides({"menu.quit": "Quit", "menu.sit": "Sit!"})
	_check(Labels.text("menu.quit") == ja["menu.quit"] and Labels.text("menu.sit") == "Sit!",
		"a shipped label that is only the English default gives way; a real rename still wins")
	Labels.set_overrides({})
	Labels.use_language("en")
	_check(Labels.text("menu.quit") == "Quit" and Labels.language() == "en", "and back in English")

	# Every translation: only known keys, every label, the same placeholders and lines as the English.
	var known := {"language.name": true}
	for entry: Array in Labels.entries():
		known[entry[0]] = true
	for d: Achievements.Definition in Achievements.load_all().definitions:
		known["achievement.%s.name" % d.id] = true
		known["achievement.%s.description" % d.id] = true
	var braces := RegEx.create_from_string("\\{[a-z_]+\\}")
	for entry: Array in Labels.languages():
		if entry[0] == "en":
			continue
		var table := Labels.read_translation(entry[0])
		var unknown := PackedStringArray()
		var untranslated := PackedStringArray()
		var mismatched := PackedStringArray()
		for key: String in table.keys():
			if not known.has(key):
				unknown.append(key)
		for key: String in known.keys():
			if not table.has(key):
				untranslated.append(key)
				continue
			var english := Labels.default_text(key) if not key.begins_with("achievement.") else ""
			if english == "":
				continue
			var want := []
			for m in braces.search_all(english):
				if not want.has(m.get_string()):
					want.append(m.get_string())
			var got := []
			for m in braces.search_all(str(table[key])):
				if not got.has(m.get_string()):
					got.append(m.get_string())
			want.sort()
			got.sort()
			if want != got or english.count("\n") != str(table[key]).count("\n") \
					or (english.ends_with("...") and not str(table[key]).ends_with("...")):
				mismatched.append(key)
		_check(unknown.is_empty(), "%s: only keys the app knows: %s" % [entry[0], unknown])
		_check(untranslated.is_empty(), "%s: every label is translated: missing %s" % [entry[0], untranslated])
		_check(mismatched.is_empty(), "%s: the same placeholders, lines and \"...\" as the English: %s" % [entry[0], mismatched])
		_check(_names_its_menu_items(table).is_empty(),
			"%s: a note that names a menu item names it as the menu shows it: %s" % [entry[0], _names_its_menu_items(table)])
		_check(_in_its_own_script(entry[0], table).is_empty(), "%s: written in its own script: %s" % [entry[0], _in_its_own_script(entry[0], table)])
		Labels.use_language(entry[0])
		_check(Labels.language() == entry[0] and Labels.text("menu.quit") == table["menu.quit"] and table["menu.quit"] != "Quit"
			and TranslationServer.get_locale().begins_with(entry[0].split("_")[0]), "%s: chosen, the app shows it" % entry[0])
		Labels.use_language("en")
	var english_table := {}
	for entry: Array in Labels.entries():
		english_table[entry[0]] = entry[1]
	_check(_names_its_menu_items(english_table).is_empty(), "and in English: %s" % [_names_its_menu_items(english_table)])

	# Steam's rich presence: a file for every language, each with the same texts to fill in.
	var steam_names := {"en": "english", "zh_CN": "schinese", "zh_TW": "tchinese", "ja": "japanese", "ko": "koreana",
		"de": "german", "es": "spanish", "fr": "french"}
	var tokens := RegEx.create_from_string("\"(#Status_[A-Za-z]+)\"\\s+\"([^\"]*)\"")
	var english_vdf := FileAccess.get_file_as_string("res://steam/rich_presence/english.vdf")
	var english_tokens := {}
	for m in tokens.search_all(english_vdf):
		english_tokens[m.get_string(1)] = m.get_string(2)
	var vdf_problems := PackedStringArray()
	var percent := RegEx.create_from_string("%[a-z]+%")
	for code: String in steam_names.keys():
		var vdf := FileAccess.get_file_as_string("res://steam/rich_presence/%s.vdf" % steam_names[code])
		if vdf == "" or not vdf.contains("\"Language\"\t\"%s\"" % steam_names[code]):
			vdf_problems.append("%s: no %s.vdf naming its language" % [code, steam_names[code]])
			continue
		var found := {}
		for m in tokens.search_all(vdf):
			found[m.get_string(1)] = m.get_string(2)
		for token: String in english_tokens.keys():
			var want_fill := []
			for m in percent.search_all(english_tokens[token]):
				want_fill.append(m.get_string())
			var got_fill := []
			for m in percent.search_all(str(found.get(token, ""))):
				got_fill.append(m.get_string())
			want_fill.sort()
			got_fill.sort()
			if not found.has(token) or want_fill != got_fill:
				vdf_problems.append("%s: %s" % [steam_names[code], token])
	_check(vdf_problems.is_empty() and english_tokens.size() == 6,
		"every language has its Steam rich presence file, with every text and what it fills in: %s" % [vdf_problems])
	# Spanish for Latin America ("latam" on Steam) has the Spanish texts in a file of its own: Steam
	# takes a file's language from inside it.
	var texts_of := func(path: String) -> Dictionary:
		var out := {}
		for m in tokens.search_all(FileAccess.get_file_as_string(path)):
			out[m.get_string(1)] = m.get_string(2)
		return out
	var latam: Dictionary = texts_of.call("res://steam/rich_presence/latam.vdf")
	_check(FileAccess.get_file_as_string("res://steam/rich_presence/latam.vdf").contains("\"Language\"\t\"latam\"")
		and latam.size() == 6 and latam == texts_of.call("res://steam/rich_presence/spanish.vdf"),
		"Latin American Spanish has its own rich presence file, with the Spanish texts")

	# Room: in each language written in Latin letters (CI has no font for the others), the Settings
	# page's captions fit their 110 pixels at the smallest size they shrink to, and the notes a mate
	# shows above its head fit their three lines (at the size of a mate 150 pixels tall).
	var font := ThemeDB.fallback_font
	var tight := PackedStringArray()
	for code: String in ["en", "de", "es", "fr"]:
		var table := english_table if code == "en" else Labels.read_translation(code)
		if table.is_empty():
			tight.append("%s: no translation" % code)
			continue
		for key: String in ["settings.break_act", "settings.break_buddy", "settings.break_every", "settings.break_message",
				"settings.character", "settings.floor_height", "settings.frame_rate", "settings.size", "settings.tempo", "settings.ui_scale",
				"settings.timer_focus", "settings.timer_break"]:
			if font.get_string_size(str(table.get(key, "")), HORIZONTAL_ALIGNMENT_LEFT, -1, StudioUI.SMALLEST_TEXT_SIZE).x > 110.0:
				tight.append("%s %s" % [code, key])
		for key: String in table.keys():
			if not (key.begins_with("break.message") or key.begins_with("fish.") or key == "race.winner" or key.begins_with("timer.done")
					or key == "timer.focus_start" or key.begins_with("timer.break_over")):
				continue
			var text := str(table[key]).replace("{name}", "Lightbulb").replace("{hider}", "Scarecrow")
			var block := font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_CENTER, 229.0, 12)
			if block.y > font.get_height(12) * MateView.NOTE_LINES + 1.0:
				tight.append("%s %s (%d lines)" % [code, key, roundi(block.y / font.get_height(12))])
	_check(tight.is_empty(), "the Settings captions and the notes above a mate fit, in English, German, Spanish and French: %s" % [tight])


# The notes in [param table] that tell the player to choose a menu item by name and do not name it
# as the menu item reads (without its "..." and anything from "{").
static func _names_its_menu_items(table: Dictionary) -> PackedStringArray:
	var pairs := [["settings.petting_note", "menu.pet"], ["settings.petting_note_touch", "menu.pet"],
		["settings.feeding_note", "menu.treat"], ["settings.feeding_note_touch", "menu.treat"],
		["settings.stick_note", "menu.stick"], ["settings.stick_note_touch", "menu.stick"],
		["settings.bed_note", "menu.bed"], ["settings.bed_note_touch", "menu.bed"],
		["settings.trampoline_note", "menu.trampoline"], ["settings.trampoline_note_touch", "menu.trampoline"],
		["settings.hide_and_seek_note", "menu.seek_play"], ["settings.hide_and_seek_note_touch", "menu.seek_play"],
		["settings.hide_and_seek_mates_note", "menu.seek_mates"], ["settings.racing_note", "menu.race"],
		["settings.racing_note_touch", "menu.race"], ["settings.fishing_note", "menu.fish"],
		["settings.fishing_note_touch", "menu.fish"], ["settings.auto_save_off", "settings.save_now"],
		["studio.check_hint", "studio.check"], ["preview.report_hint", "preview.check"],
		["editor.fps_per_frame", "editor.same_time"], ["editor.no_animations", "editor.add"],
		["studio.ai_no_key", "studio.tab_keys"], ["help.about_ai_in_app", "studio.tab_keys"],
		["help.about_licenses", "help.licenses_title"], ["settings.timer_note", "menu.timer"],
		["settings.timer_note_touch", "menu.timer"]]
	var wrong := PackedStringArray()
	for pair: Array in pairs:
		if not table.has(pair[0]) or not table.has(pair[1]):
			continue
		var item := str(table[pair[1]]).get_slice("{", 0).strip_edges()
		if item.ends_with("..."):
			item = item.left(-3).strip_edges()
		if item != "" and not str(table[pair[0]]).contains(item):
			wrong.append("%s (%s)" % [pair[0], item])
	return wrong


# The texts in [param table] (the translation [param code]) written in another language's script:
# Han, kana or Hangul in German, Spanish or French; kana, Hangul or simplified-only characters in
# Traditional Chinese.
static func _in_its_own_script(code: String, table: Dictionary) -> PackedStringArray:
	var other := ""
	if code in ["de", "es", "fr"]:
		other = "[\\x{3040}-\\x{30ff}\\x{3400}-\\x{9fff}\\x{ac00}-\\x{d7af}]"
	elif code == "zh_TW":
		other = "[\\x{3040}-\\x{30ff}\\x{ac00}-\\x{d7af}个们这为时说设钮页键击动画开关门认进选从边还没让对话么样经过发现实显图标错误长帮删载档夹储]"
	if other == "":
		return PackedStringArray()
	var pattern := RegEx.create_from_string(other)
	var found := PackedStringArray()
	for key: String in table.keys():
		if pattern.search(str(table[key])) != null:
			found.append(key)
	return found


func _test_taskbar() -> void:
	print("The taskbar")
	var built := OS.get_name() in ["Linux", "Windows"]
	if DesktopInfo.watch() != null:
		_check(DesktopInfo.watch().has_method("set_in_taskbar") and DesktopInfo.watch().has_method("seconds_since_input"),
			"the DesktopWatch extension can keep windows out of the taskbar and tell when the keyboard was last used")
		_check(int(DesktopInfo.watch().call("in_taskbar", 0)) == -1 and not bool(DesktopInfo.watch().call("set_in_taskbar", 0, false)),
			"and refuses a window that is not there")
	else:
		_check(not built, "the DesktopWatch extension is here")
	DesktopInfo.fake = {"taskbar": {}, "input": 400.0}
	_check(DesktopInfo.can_hide_from_taskbar() and DesktopInfo.set_in_taskbar(root, false) and DesktopInfo.in_taskbar(root) == 0,
		"a window is kept out of the taskbar")
	_check(DesktopInfo.set_in_taskbar(root, true) and DesktopInfo.in_taskbar(root) == 1, "and put back in")
	_check(is_equal_approx(DesktopInfo.seconds_since_input(), 400.0), "how long since the keyboard or mouse was used")
	DesktopInfo.fake = {}


# ---- The buddy toolkit ------------------------------------------------------------------------

func _test_labels() -> void:
	print("Labels")
	_check(Labels.text("menu.quit") == "Quit", "a default label")
	_check(Labels.text("menu.tempo_bpm", {"bpm": 120}) == "120 BPM", "placeholders are filled in")
	_check(Labels.text("app.report_title") == "Buddy Studio Desktop characters", "{app} is always available")
	_check(Labels.text("no.such.key") == "no.such.key", "an unknown key shows itself")
	_check(Labels.text("move.unknown", {}, "Fallback") == "Fallback", "a fallback for keys not listed")
	Labels.set_overrides({"menu.quit": "Bye!", "app.name": "PetPal", "move.moonwalk": "Space Glide", "x": 5})
	_check(Labels.text("menu.quit") == "Bye!", "a renamed label")
	_check(Labels.text("app.report_title") == "PetPal characters", "the renamed app name is used everywhere")
	_check(Labels.move_name(Moves.find("moonwalk")) == "Space Glide", "a built-in move can be renamed")
	_check(Routine.all()[0].display_name == "Disco Fever", "routines are named by labels")
	_check(not Labels.overrides().has("x"), "only text is accepted as a label")
	Labels.set_overrides({"app.name": "{app} loop"})
	_check(Labels.text("app.report_title") == "{app} loop characters", "a name containing {app} cannot loop for ever")
	Labels.set_overrides({})

	# Every label key written in a script must be listed in Labels.DEFAULTS.
	var known := {}
	for entry: Array in Labels.entries():
		known[entry[0]] = true
	var pattern := RegEx.create_from_string("\"((?:app|menu|routine|studio|settings|editor|preview|help|break|seek|race|fish|timer|hat|colour)\\.[a-z0-9_]+)\"")
	var missing := PackedStringArray()
	for path in _scripts("res://"):
		for m in pattern.search_all(FileAccess.get_file_as_string(path)):
			if not known.has(m.get_string(1)):
				missing.append("%s (%s)" % [m.get_string(1), path.get_file()])
	_check(missing.is_empty(), "every label used in a script is listed: missing %s" % [missing])
	var shipped := BuddyConfig.read_json_object(BuddyConfig.PROJECT_LABELS)
	var unknown := PackedStringArray()
	for key: String in shipped.keys():
		if not known.has(key):
			unknown.append(key)
	_check(not shipped.is_empty() and unknown.is_empty(), "config/labels.json only has known keys: %s" % [unknown])
	# A label in the shipped file that differs from its English default wins over every
	# translation, so an old wording left there shows in English in every language.
	var stale := PackedStringArray()
	for key: String in shipped.keys():
		if Labels.DEFAULTS.has(key) and str(shipped[key]) != Labels.DEFAULTS[key]:
			stale.append(key)
	_check(stale.is_empty(), "config/labels.json says what the English defaults say: %s" % [stale])


## Every .gd file under [param dir], skipping hidden folders.
func _scripts(dir: String) -> PackedStringArray:
	var out := PackedStringArray()
	var access := DirAccess.open(dir)
	if access == null:
		return out
	for file in access.get_files():
		if file.ends_with(".gd"):
			out.append(dir.path_join(file))
	for sub in access.get_directories():
		if not sub.begins_with("."):
			out.append_array(_scripts(dir.path_join(sub)))
	return out


func _test_help() -> void:
	print("In-app help")
	var pages := HelpPages.pages()
	_check(pages.size() >= 14, "the help has its pages (%d)" % pages.size())
	var problems := PackedStringArray()
	var known := RegEx.create_from_string("\\{(app|version|characters_folder|user_folder|inbox|exports|settings_file|author|email)\\}")
	for page in pages:
		if str(page["title"]).strip_edges() == "" or str(page["text"]).strip_edges() == "":
			problems.append("%s is empty" % page["id"])
		if known.search(str(page["title"]) + str(page["text"])) != null:
			problems.append("%s has a placeholder left" % page["id"])
		# (The licenses page is the licenses' own words, not Markdown, so it is left out of this one.)
		if page["id"] != HelpPages.LICENSES_ID and (str(page["text"]).contains("**") or str(page["text"]).contains("](")):
			problems.append("%s has Markdown left over" % page["id"])
	_check(problems.is_empty(), "every page has a title and text, all filled in: %s" % [problems])
	var about: Dictionary = pages[pages.size() - 1]
	_check(about["id"] == HelpPages.ABOUT_ID and str(about["text"]).contains(Credits.AUTHOR)
		and str(about["text"]).contains("[url=mailto:%s]" % Credits.EMAIL), "the last page is About and credits, with the author and a link to e-mail them")
	_check(HelpPages.to_bbcode("**Bold** and `code` and [a link](https://x.y)") == "[b]Bold[/b] and [code][color=%s]code[/color][/code] and [url=https://x.y]a link[/url]" % HelpPages.CODE_COLOR,
		"bold, code and links")
	_check(HelpPages.to_bbcode("a point [x, y]") == "a point [lb]x, y[rb]", "stray brackets are shown, not read as tags")
	_check(HelpPages.to_bbcode("| A | B |\n| --- | --- |\n| 1 | 2 |").begins_with("[table=2][cell][b]A[/b]"), "tables, with a bold header")
	_check(Credits.line().contains(Credits.EMAIL), "--help names the author and their e-mail address")
	var licenses: Dictionary = pages[pages.size() - 2]
	var license_text := str(licenses["text"])
	_check(licenses["id"] == HelpPages.LICENSES_ID and license_text.contains("Godot Engine")
		and license_text.contains("Permission is hereby granted") and license_text.contains("FreeType"),
		"the open-source licenses come just before About: Godot's MIT license and its libraries'")


func _test_config() -> void:
	print("Toolkit settings")
	_check(BuddyConfig.resolve_path("{user}/characters") == "user://characters", "{user} is the user folder")
	_check(BuddyConfig.resolve_path("{user}") == "user://", "{user} alone")
	_check(BuddyConfig.resolve_path("res://characters/") == "res://characters", "res:// paths are kept")
	_check(BuddyConfig.resolve_path("D:\\Buddies\\") == "D:/Buddies", "back slashes and trailing slashes are tidied")
	_check(BuddyConfig.resolve_path("{exe}/characters") == "res://characters", "{exe} is the project folder from the editor")
	_check(BuddyConfig.resolve_path("") == "", "an empty path stays empty")
	var config := BuddyConfig.new()
	config.apply({"characters_search": ["{user}/characters", "{exe}/characters", "res://characters", 5],
		"inbox_mode": "nonsense", "inbox_watch_seconds": -3, "default_character": "Remix", "studio_in_menu": "yes"})
	_check(config.search_folders() == PackedStringArray(["user://characters", "res://characters"]),
		"search folders are resolved and repeats dropped: %s" % [config.search_folders()])
	_check(config.search_folders("C:/extra")[0] == "C:/extra", "the command line's folder comes first")
	_check(config.inbox_mode == "update" and is_equal_approx(config.inbox_watch_seconds, 0.0), "bad values are ignored or kept in range")
	_check(config.default_character == "remix" and config.studio_in_menu, "ids are lower case; values of the wrong type are ignored")
	var shipped := BuddyConfig.new()
	_check(FileAccess.file_exists(BuddyConfig.PROJECT_FILE) and shipped.apply_file(BuddyConfig.PROJECT_FILE) == "",
		"config/buddy_config.json is valid")
	_check(shipped.to_dict() == BuddyConfig.new().to_dict(), "the shipped settings match the defaults they document")
	_check(BuddyConfig.is_writable("res://characters") == OS.has_feature("editor"), "res:// is only writable from the editor")


func _test_command_line() -> void:
	print("Command line")
	var o := CommandLine.parse(PackedStringArray(["--add-character", "a.zip", "--add-character", "b", "--update",
		"--name", "Bob", "--export", "kori", "--format", "SHEET", "--scale", "0.5", "--verbose"]))
	_check(o.add_characters == PackedStringArray(["a.zip", "b"]) and o.mode == "update" and o.name == "Bob",
		"--add-character can be repeated, with --name and --update")
	_check(o.export_character == "kori" and o.export_format == "sheet" and is_equal_approx(o.scale, 0.5) and o.verbose,
		"export options")
	_check(o.is_batch() and not CommandLine.parse(PackedStringArray(["--character", "remix"])).is_batch(),
		"jobs are told apart from running the mates")
	_check(CommandLine.parse(PackedStringArray(["--scale", "nope"])).scale == 1.0, "a bad number is ignored")
	var studio := CommandLine.parse(PackedStringArray(["--studio", "--config", "x.json"]))
	_check(studio.studio and studio.config_file == "x.json" and not studio.is_batch(), "--studio opens Buddy Studio (it is not a job that quits)")
	# --help lists the options for what the build has, and only those.
	var no_fishing := CommandLine.help_text(_build_without(["fishing"]))
	var bare := CommandLine.help_text(_build_without(["fishing", "hide_and_seek", "hide_and_seek_mates", "inbox"]))
	_check(CommandLine.help_text() == CommandLine.HELP_TEXT and CommandLine.HELP_TEXT.contains("--fish-soon"),
		"--help lists every option in a build with everything")
	_check(not no_fishing.contains("--fish") and not no_fishing.contains("bites") and no_fishing.contains("--hide-and-seek")
		and no_fishing.contains("--verbose"), "and in a build without fishing, no --fish or --fish-soon")
	_check(not bare.contains("--hide-and-seek") and not bare.contains("hides from you") and not bare.contains("--import-inbox")
		and bare.contains("--nap") and bare.contains("--export <id or folder>") and bare.contains("Automation"),
		"nor, without the games and the inbox, their options, but every other: %s" % [bare.split("\n").size()])
	_check(CommandLine.parse(PackedStringArray(["--inside"])).inside and not studio.inside, "--inside keeps the mates in the app's window")
	var timed := CommandLine.parse(PackedStringArray(["--timer", "25", "--fresh"]))
	var refused := PackedStringArray()
	for wrong: Array in [["--timer"], ["--timer", "0"], ["--timer", "601"], ["--timer", "soon"], ["--timer", "-5"]]:
		var o2 := CommandLine.parse(PackedStringArray(wrong))
		if o2.problem == "" or o2.timer != 0:
			refused.append(" ".join(wrong))
	_check(timed.timer == 25 and timed.fresh and timed.problem == "" and not timed.is_batch() and refused.is_empty(),
		"--timer 25 starts a timer on the first mate; no number, or one outside 1 to 600, is refused: %s" % [refused])
	_check(CommandLine.HELP_TEXT.contains("--timer <minutes>") and not CommandLine.help_text(_build_without(["timers"])).contains("--timer")
		and not CommandLine.help_text(_build_without(["timers"])).contains("rings when the time is up"),
		"--help lists --timer, except in a build without timers")


## A test picture: a strip of see-through pixels on the left, then more colours than a GIF can hold.
func _gradient(w: int, h: int, shift: int) -> Image:
	var image := Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	for y in range(h):
		for x in range(w):
			if x < 4:
				image.set_pixel(x, y, Color(0, 0, 0, 0))
			else:
				image.set_pixel(x, y, Color8((x * 7 + shift) % 256, (y * 9) % 256, ((x + y) * 5) % 256, 255))
	return image


func _test_gif() -> void:
	print("GIF encoder and decoder")
	var frames: Array[Image] = [_gradient(40, 30, 0), _gradient(40, 30, 90)]
	var options := GifEncoder.Options.new()
	var bytes := GifEncoder.encode(frames, PackedFloat64Array([0.1, 0.25]), options)
	_check(GifDecoder.is_gif(bytes), "writes a GIF")
	var decoded: Variant = GifDecoder.decode(bytes)
	_check(decoded is GifDecoder.Decoded, "reads it back: %s" % (decoded if decoded is String else "yes"))
	if not decoded is GifDecoder.Decoded:
		return
	var gif: GifDecoder.Decoded = decoded
	_check(gif.frames.size() == 2 and gif.width == 40 and gif.height == 30, "frame count and size survive")
	_check(gif.durations == PackedFloat64Array([0.1, 0.25]) and gif.loop_count == 0, "timing and looping survive")
	_check(gif.frames[1].get_pixel(1, 1).a == 0.0 and gif.frames[1].get_pixel(20, 20).a == 1.0, "see-through stays see-through")
	var error := 0.0
	for y in range(30):
		for x in range(4, 40):
			var a := frames[1].get_pixel(x, y)
			var b := gif.frames[1].get_pixel(x, y)
			error += absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b)
	_check(error / (30 * 36 * 3) < 0.03, "1000+ colours squeeze into 255 closely (%.4f)" % (error / (30 * 36 * 3)))

	# Few colours over many pixels: the palette is exact, and the compression table fills up and
	# starts again many times, which must decode to exactly the same picture.
	var colours := [Color8(255, 0, 0), Color8(0, 255, 0), Color8(0, 0, 255), Color8(255, 255, 255)]
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var noise := Image.create_empty(300, 300, false, Image.FORMAT_RGBA8)
	for y in range(300):
		for x in range(300):
			noise.set_pixel(x, y, colours[rng.randi_range(0, 3)])
	var one: Array[Image] = [noise]
	options.loop_count = 1
	var back: GifDecoder.Decoded = GifDecoder.decode(GifEncoder.encode(one, PackedFloat64Array([0.05]), options))
	_check(back.frames[0].get_data() == noise.get_data(), "a 300x300 picture of 4 colours comes back exactly")
	_check(back.loop_count == 1, "a GIF that plays once says so")
	var tiny: Array[Image] = [Image.create_empty(1, 1, false, Image.FORMAT_RGBA8)]
	_check(GifDecoder.decode(GifEncoder.encode(tiny, PackedFloat64Array([0.0]), GifEncoder.Options.new())) is GifDecoder.Decoded,
		"a 1x1 see-through picture works")
	var no_frames: Array[Image] = []
	_check(GifEncoder.encode(no_frames, PackedFloat64Array(), null).is_empty(), "no frames, no file")
	_check(GifDecoder.decode(PackedByteArray([1, 2, 3])) is String, "rubbish is reported, not crashed on")
	# A GIF made by another program.
	var outside: Variant = GifDecoder.decode_file("res://tests/fixtures/external_encoder.gif")
	_check(outside is GifDecoder.Decoded and (outside as GifDecoder.Decoded).frames.size() == 6
		and (outside as GifDecoder.Decoded).width == 300, "reads a GIF made by another program")


func _test_exporter() -> void:
	print("Exporting")
	_check(FrameExporter.grid_for(16, 8) == [8, 2], "16 frames: 8 x 2")
	_check(FrameExporter.grid_for(5, 8) == [5, 1], "fewer frames than columns: one row")
	_check(FrameExporter.grid_for(12, 8) == [6, 2], "an exactly full grid is preferred")
	_check(FrameExporter.grid_for(13, 8, 300) == [13, 1], "a prime number of frames: one row, if it fits")
	_check(FrameExporter.grid_for(13, 8, 2000) == [8, 2], "otherwise the last row is part-empty")
	var entry := FrameExporter.manifest_entry("x_8x2.png", {"columns": 8, "rows": 2, "count": 13}, PackedFloat64Array([0.1, 0.1]))
	_check(entry["count"] == 13 and is_equal_approx(entry["fps"], 10.0) and not entry.has("durations"), "a sheet's character.json entry")
	var uneven := FrameExporter.manifest_entry("x.png", {"columns": 2, "rows": 1, "count": 2}, PackedFloat64Array([0.1, 0.3]))
	_check(uneven["durations"] == [100, 300] and not uneven.has("count"), "uneven timing is listed frame by frame")

	var dir := "res://characters/_templates/image_pack"
	var clip: Variant = FrameExporter.clip_frames(dir, "walk")
	_check(clip is FrameExporter.Clip and (clip as FrameExporter.Clip).frames.size() == 8, "reads an animation's frames")
	_check(FrameExporter.clip_frames(dir, "nope") is String, "an unknown animation is reported")
	if not clip is FrameExporter.Clip:
		return
	var walk: FrameExporter.Clip = clip
	_check(is_equal_approx(walk.durations[0], 1.0 / 12.0), "with the timing the app uses")
	var request := FrameExporter.Request.new()
	var out := SCRATCH.path_join("export")
	request.format = FrameExporter.Format.SHEET
	var sheet: Variant = FrameExporter.save_frames(walk.frames, walk.durations, out.path_join("walk"), request)
	_check(sheet is PackedStringArray and (sheet as PackedStringArray)[0].ends_with("walk_8x1.png")
		and FileAccess.file_exists((sheet as PackedStringArray)[0]), "a PNG sprite sheet named the way the app reads it")
	request.format = FrameExporter.Format.FRAMES
	request.scale = 0.5
	var many: Variant = FrameExporter.save_frames(walk.frames, walk.durations, out.path_join("walk_frames"), request)
	_check(many is PackedStringArray and (many as PackedStringArray).size() == 8, "one PNG per frame")
	var half: Variant = SpritePackLoader.read_image((many as PackedStringArray)[0]) if many is PackedStringArray else many
	_check(half is Image and (half as Image).get_width() == roundi(walk.frames[0].get_width() * 0.5), "resized on the way out")
	request.format = FrameExporter.Format.GIF
	request.scale = 1.0
	var gif_path: Variant = FrameExporter.save_frames(walk.frames, walk.durations, out.path_join("walk"), request)
	var again: Variant = GifDecoder.decode_file((gif_path as PackedStringArray)[0]) if gif_path is PackedStringArray else gif_path
	_check(again is GifDecoder.Decoded and (again as GifDecoder.Decoded).frames.size() == 8, "an animated GIF")

	# Two frames are the same picture if they look the same: what colour is kept under a wholly
	# see-through pixel does not count.
	var one := Image.create_empty(4, 2, false, Image.FORMAT_RGBA8)
	one.set_pixel(1, 0, Color8(200, 40, 40, 255))
	one.set_pixel(2, 1, Color8(10, 20, 30, 128))
	var other := one.duplicate() as Image
	other.set_pixel(0, 0, Color8(90, 90, 90, 0))
	var changed := one.duplicate() as Image
	changed.set_pixel(1, 0, Color8(200, 40, 41, 255))
	var fainter := one.duplicate() as Image
	fainter.set_pixel(2, 1, Color8(10, 20, 30, 127))
	_check(FrameExporter.same_picture(one, other) and not FrameExporter.same_picture(one, changed)
			and not FrameExporter.same_picture(one, fainter) and not FrameExporter.same_picture(one, Image.create_empty(4, 3, false, Image.FORMAT_RGBA8)),
		"frames are compared by what they show, whatever colour hides under their see-through pixels")


func _test_ai_prompt() -> void:
	print("AI prompts")
	var brief := AiPrompt.Brief.new()
	brief.name = "Mochi"
	brief.frame_size = 256
	var walk := AiPrompt.animation_prompt(brief, "walk")
	_check(walk.contains("Mochi") and walk.contains("walk_8x1.png") and walk.contains("2048 x 256"), "a sheet prompt gives the grid, size and file name")
	_check(not walk.contains("{"), "every placeholder is filled in")
	brief.background = "green"
	var dance := AiPrompt.animation_prompt(brief, "dance_wave", 4, 2)
	_check(dance.contains("#00FF00") and dance.contains("dance_wave_4x2.png") and dance.contains("Wave"), "a green-screen dance with its own grid")
	var pack := AiPrompt.pack_prompt(brief, AiPrompt.standard_keys())
	_check(pack.contains("idle_8x1.png") and pack.contains("dance_8x2.png") and pack.contains("Character design sheet"), "a whole buddy at once")
	_check(AiPrompt.gif_prompt(brief, "sleep").contains("sleep.gif"), "a prompt for animation tools that make GIFs")
	var copy := AiPrompt.Brief.from_dict(brief.to_dict())
	_check(copy.name == "Mochi" and copy.background == "green", "a brief can be saved and read back")
	var kori := AiPrompt.load_brief("res://characters/kori")
	_check(kori.name == "Kori" and kori.description.contains("ice cube"), "Kori ships with a sample brief")


func _test_ai_keys() -> void:
	print("Your own AI keys (offline: nothing is sent anywhere)")
	# The real environment is put aside, so a developer's own key cannot affect (or leak into) the tests.
	var saved_environment := {}
	for provider: String in AiKeys.PROVIDERS:
		for variable: String in AiKeys.ENVIRONMENT[provider]:
			saved_environment[variable] = OS.get_environment(variable)
			OS.unset_environment(variable)
	var real_file := AiKeys.file_path
	AiKeys.file_path = SCRATCH.path_join("ai_keys.cfg")
	DirAccess.remove_absolute(AiKeys.file_path)
	var fake := "FAKE-TEST-KEY-1234"

	_check(not AiKeys.has_key(AiKeys.GEMINI) and not AiKeys.has_key(AiKeys.ANTHROPIC), "no key until the user adds one")
	_check(AiKeys.set_key(AiKeys.GEMINI, "  " + fake + "  ") == "" and AiKeys.get_key(AiKeys.GEMINI) == fake, "a key can be saved (spaces trimmed)")
	_check(AiKeys.key_source(AiKeys.GEMINI) == "saved" and AiKeys.masked(fake) == "••••••••1234", "it is only ever shown masked")
	_check(not FileAccess.get_file_as_bytes(AiKeys.file_path).get_string_from_ascii().contains(fake), "it is not stored as plain text")
	_check(AiKeys.set_key(AiKeys.GEMINI, "two words") != "" and AiKeys.set_key("other", fake) != "" and AiKeys.set_key(AiKeys.GEMINI, "") != "",
		"nonsense keys and unknown providers are refused")
	_check(AiKeys.text_provider() == AiKeys.GEMINI, "text uses the provider that has a key")
	OS.set_environment("ANTHROPIC_API_KEY", "ENV-FAKE-9999")
	_check(AiKeys.get_key(AiKeys.ANTHROPIC) == "ENV-FAKE-9999" and AiKeys.key_source(AiKeys.ANTHROPIC) == "ANTHROPIC_API_KEY", "an environment variable works too")
	OS.unset_environment("ANTHROPIC_API_KEY")
	_check(AiKeys.remove_key(AiKeys.GEMINI) == "" and not AiKeys.has_key(AiKeys.GEMINI), "a key can be removed")
	_check(not FileAccess.file_exists(AiKeys.file_path) and AiKeys.model(AiKeys.GEMINI, AiKeys.KIND_TEXT) == AiKeys.DEFAULT_MODELS["gemini/text"],
		"with the last key gone and nothing else kept, no file is left (Godot reports an error when it encrypts nothing)")
	_check(AiKeys.model(AiKeys.GEMINI, AiKeys.KIND_IMAGE) == AiKeys.DEFAULT_MODELS["gemini/image"], "models start at the defaults")
	AiKeys.set_model(AiKeys.ANTHROPIC, AiKeys.KIND_TEXT, "my-model")
	_check(AiKeys.model(AiKeys.ANTHROPIC, AiKeys.KIND_TEXT) == "my-model", "a model can be chosen")
	AiKeys.set_model(AiKeys.ANTHROPIC, AiKeys.KIND_TEXT, "")
	_check(AiKeys.model(AiKeys.ANTHROPIC, AiKeys.KIND_TEXT) == AiKeys.DEFAULT_MODELS["anthropic/text"], "and set back to the default")
	_check(not AiKeys.scrub("refused key " + fake, fake).contains(fake), "a key is taken out of any message")

	# Requests, built but never sent.
	var gemini := AiClient.build_text_request(AiKeys.GEMINI, fake, "gemini-test", "Hello")
	var gemini_body: Dictionary = JSON.parse_string(gemini["body"])
	_check(gemini["url"] == "https://generativelanguage.googleapis.com/v1beta/models/gemini-test:generateContent"
		and (gemini["headers"] as PackedStringArray).has("x-goog-api-key: " + fake)
		and gemini_body["contents"][0]["parts"][0]["text"] == "Hello" and not gemini["url"].contains(fake),
		"a Gemini request (the key goes in a header, never in the address)")
	var claude := AiClient.build_text_request(AiKeys.ANTHROPIC, fake, "claude-test", "Hello")
	var claude_body: Dictionary = JSON.parse_string(claude["body"])
	_check(claude["url"] == "https://api.anthropic.com/v1/messages" and (claude["headers"] as PackedStringArray).has("x-api-key: " + fake)
		and (claude["headers"] as PackedStringArray).has("anthropic-version: 2023-06-01") and claude_body["model"] == "claude-test"
		and claude_body["messages"][0]["content"] == "Hello" and claude_body["max_tokens"] > 0, "an Anthropic request")
	var picture := AiClient.build_image_request(fake, "image-test", "Draw", ["TEXT", "IMAGE"])
	_check((JSON.parse_string(picture["body"]) as Dictionary)["generationConfig"]["responseModalities"] == ["TEXT", "IMAGE"], "a Gemini picture request")

	# Replies, as the providers send them.
	_check(AiClient.parse_text_reply(AiKeys.GEMINI, 200, '{"candidates":[{"content":{"parts":[{"text":"A cube."}]}}]}').get("text") == "A cube.", "reads Gemini's text")
	_check(AiClient.parse_text_reply(AiKeys.ANTHROPIC, 200, '{"content":[{"type":"thinking","thinking":"hmm"},{"type":"text","text":"A cube."}]}').get("text") == "A cube.",
		"reads Claude's text, skipping its thinking")
	_check(str(AiClient.parse_text_reply(AiKeys.ANTHROPIC, 401, '{"type":"error","error":{"type":"authentication_error","message":"invalid x-api-key"}}').get("error")).contains("refused the key"),
		"a refused key is explained")
	_check(str(AiClient.parse_text_reply(AiKeys.GEMINI, 400, '{"error":{"code":400,"message":"API key not valid. Please pass a valid API key.","status":"INVALID_ARGUMENT"}}').get("error")).contains("refused the key"),
		"Gemini's way of refusing a key is explained the same way")
	_check(str(AiClient.parse_text_reply(AiKeys.GEMINI, 404, '{"error":{"code":404,"message":"not found"}}').get("error")).contains("model"), "an unknown model is explained")
	_check(str(AiClient.parse_text_reply(AiKeys.GEMINI, 200, '{"promptFeedback":{"blockReason":"SAFETY"}}').get("error")).contains("blocked"), "a blocked request is explained")
	_check(str(AiClient.parse_text_reply(AiKeys.ANTHROPIC, 200, '{"content":[],"stop_reason":"refusal"}').get("error")).contains("declined"),
		"a request Claude declines is explained")
	_check(str(AiClient.parse_text_reply(AiKeys.ANTHROPIC, 200, '{"content":[{"type":"thinking","thinking":"hmm"}],"stop_reason":"max_tokens"}').get("error")).contains("cut short"),
		"and so is an answer that ran out of room")
	var png := Image.create_empty(6, 4, false, Image.FORMAT_RGBA8)
	png.fill(Color.RED)
	var data := Marshalls.raw_to_base64(png.save_png_to_buffer())
	var draft := Marshalls.raw_to_base64(Image.create_empty(2, 2, false, Image.FORMAT_RGBA8).save_png_to_buffer())
	var image_reply := AiClient.parse_image_reply(200, JSON.stringify({"candidates": [{"content": {"parts": [
		{"text": "Here it is"}, {"inlineData": {"mimeType": "image/png", "data": data}},
		{"thought": true, "inlineData": {"mimeType": "image/png", "data": draft}}]}}]}))
	_check(image_reply.has("image") and (image_reply["image"] as Image).get_size() == Vector2i(6, 4) and image_reply["text"] == "Here it is",
		"reads Gemini's picture, skipping drafts")
	_check(AiClient.parse_image_reply(200, '{"candidates":[{"content":{"parts":[{"text":"I cannot"}]}}]}').has("error"), "a reply without a picture is explained")
	_check(AiPrompt.description_request(AiPrompt.Brief.new()).contains("desktop pet"), "the description request is worded from the templates")

	# The lists of models: built-in until fetched, then the latest (recommended first).
	DirAccess.remove_absolute(AiKeys.file_path)
	var builtin := AiKeys.model_choices(AiKeys.GEMINI, AiKeys.KIND_IMAGE)
	_check(builtin == PackedStringArray(AiKeys.FALLBACK_MODELS["gemini/image"]) and builtin[0] == AiKeys.DEFAULT_MODELS["gemini/image"]
		and AiKeys.models_fetched_at(AiKeys.GEMINI) == 0, "until a list is fetched, the built-in one is offered, the default first")
	var list_request := AiClient.build_models_request(AiKeys.GEMINI, fake)
	_check(list_request["method"] == HTTPClient.METHOD_GET and not str(list_request["url"]).contains(fake)
		and (list_request["headers"] as PackedStringArray).has("x-goog-api-key: " + fake), "the list of models is asked for with the key in a header")
	var gemini_list := AiClient.parse_models_reply(AiKeys.GEMINI, 200, JSON.stringify({"models": [
		{"name": "models/gemini-9-zeta", "supportedGenerationMethods": ["generateContent", "countTokens"]},
		{"name": "models/gemini-4-hydrogen", "supportedGenerationMethods": ["generateContent"]},
		{"name": "models/gemini-3.6-flash", "supportedGenerationMethods": ["generateContent"]},
		{"name": "models/gemini-nano-banana-2.1", "supportedGenerationMethods": ["generateContent"]},
		{"name": "models/gemini-9-flash-image", "supportedGenerationMethods": ["generateContent"]},
		{"name": "models/text-embedding-9", "supportedGenerationMethods": ["embedContent"]},
		{"name": "models/gemini-9-flash-tts", "supportedGenerationMethods": ["generateContent"]},
		{"name": "models/imagen-9", "supportedGenerationMethods": ["predict"]}]}))
	_check(gemini_list.get("text") == PackedStringArray(["gemini-4-hydrogen", "gemini-3.6-flash", "gemini-9-zeta"]),
		"Gemini's text models: recommended first, then the newest; no embeddings, speech or other kinds: %s" % [gemini_list.get("text")])
	_check(gemini_list.get("image") == PackedStringArray(["gemini-nano-banana-2.1", "gemini-9-flash-image"]), "Gemini's picture models")
	var claude_list := AiClient.parse_models_reply(AiKeys.ANTHROPIC, 200, JSON.stringify({"data": [
		{"type": "model", "id": "claude-next-6", "display_name": "Claude Next"},
		{"type": "model", "id": "claude-sonnet-5-5", "display_name": "Claude Sonnet 5.5"}], "has_more": false}))
	_check(claude_list.get("text") == PackedStringArray(["claude-sonnet-5-5", "claude-next-6"]), "Claude's models, recommended first")
	_check(str(AiClient.parse_models_reply(AiKeys.ANTHROPIC, 401, '{"type":"error","error":{"message":"invalid x-api-key"}}').get("error")).contains("refused the key"),
		"a refused key is explained when listing models too")
	_check(AiClient.parse_models_reply(AiKeys.GEMINI, 200, '{"models": []}').has("error"), "an empty list is explained, and the old list kept")
	AiKeys.remember_models(AiKeys.GEMINI, gemini_list)
	_check(AiKeys.model_choices(AiKeys.GEMINI, AiKeys.KIND_TEXT)[2] == "gemini-9-zeta" and AiKeys.models_fetched_at(AiKeys.GEMINI) > 0,
		"a fetched list replaces the built-in one, with its date")
	AiKeys.set_model(AiKeys.GEMINI, AiKeys.KIND_TEXT, "my-own-model")
	_check(AiKeys.model_choices(AiKeys.GEMINI, AiKeys.KIND_TEXT)[0] == "my-own-model", "a model typed by hand stays in the list")

	DirAccess.remove_absolute(AiKeys.file_path)
	AiKeys.file_path = real_file
	for variable: String in saved_environment.keys():
		if saved_environment[variable] != "":
			OS.set_environment(variable, saved_environment[variable])


func _test_user_files() -> void:
	print("The user's files: safe to save, kept when unreadable, brought along after the rename")
	var base := SCRATCH.path_join("files")
	BuddyImporter._remove_tree(base)
	var file := base.path_join("deep/notes.json")
	_check(UserFiles.write_text(file, "one") == "" and UserFiles.write_text(file, "two") == ""
		and FileAccess.get_file_as_string(file) == "two" and not FileAccess.file_exists(file + ".tmp"),
		"a file is written whole, over the old one, with nothing left lying about")

	# An earlier version's folder, next to today's.
	var old_folder := base.path_join("DeskDancer")
	var new_folder := base.path_join("Buddy Studio Desktop")
	DirAccess.make_dir_recursive_absolute(old_folder.path_join("characters/mine"))
	DirAccess.make_dir_recursive_absolute(old_folder.path_join("characters/both"))
	DirAccess.make_dir_recursive_absolute(new_folder.path_join("characters/both"))
	for path: String in [old_folder.path_join(UserFiles.SETTINGS_FILE), old_folder.path_join("labels.json"),
			old_folder.path_join("characters/mine/idle.png"), old_folder.path_join("deskdancer.log")]:
		UserFiles.write_text(path, "old")
	UserFiles.write_text(new_folder.path_join("labels.json"), "new")
	var moved := UserFiles.bring_old_files(new_folder)
	_check(FileAccess.get_file_as_string(new_folder.path_join(UserFiles.SETTINGS_FILE)) == "old"
		and FileAccess.file_exists(new_folder.path_join("characters/mine/idle.png")) and moved.size() == 2,
		"settings and buddies from the DeskDancer folder are brought over: %s" % [moved])
	_check(FileAccess.get_file_as_string(new_folder.path_join("labels.json")) == "new"
		and FileAccess.file_exists(old_folder.path_join("deskdancer.log")), "nothing that is there already is replaced, and logs stay behind")
	_check(UserFiles.bring_old_files(new_folder).is_empty(), "and the second start has nothing left to do")

	# Settings: an unreadable file is kept, and two copies of the app do not undo each other.
	var real_settings := AppSettings.file_path
	AppSettings.file_path = base.path_join("settings-test.json")
	UserFiles.write_text(AppSettings.file_path, "{ \"bpm\": 16")
	var from_broken := AppSettings.load_from_disk()
	from_broken.save()
	_check(FileAccess.get_file_as_string(AppSettings.file_path + ".unreadable") == "{ \"bpm\": 16"
		and AppSettings.load_from_disk().bpm == 120.0, "a settings file that cannot be read is kept before it is replaced")
	var mates := AppSettings.load_from_disk()
	var studio := AppSettings.load_from_disk()
	studio.bpm = 80.0
	studio.gravity = false
	studio.save()
	mates.wander = false
	mates.save()
	var merged := AppSettings.load_from_disk()
	_check(merged.bpm == 80.0 and not merged.gravity and not merged.wander and mates.bpm == 80.0,
		"a second copy of the app (Buddy Studio on its own) and the mates keep each other's changes")
	mates.bpm = 160.0
	mates.save()
	_check(AppSettings.load_from_disk().bpm == 160.0, "and a setting changed in both is the one saved last")
	AppSettings.file_path = real_settings

	# AI keys saved before the rename can still be read; an unreadable file is kept.
	var saved_environment := {}
	for provider: String in AiKeys.PROVIDERS:
		for variable: String in AiKeys.ENVIRONMENT[provider]:
			saved_environment[variable] = OS.get_environment(variable)
			OS.unset_environment(variable)
	var real_keys := AiKeys.file_path
	AiKeys.file_path = base.path_join("ai_keys.cfg")
	AiKeys.set_key(AiKeys.GEMINI, "OLD-FAKE-KEY-9876")
	var as_saved := ConfigFile.new()
	as_saved.load_encrypted_pass(AiKeys.file_path, AiKeys._password())
	as_saved.save_encrypted_pass(AiKeys.file_path, AiKeys._password(AiKeys.OLD_PASSWORD_PREFIXES[0]))
	_check(AiKeys.get_key(AiKeys.GEMINI) == "OLD-FAKE-KEY-9876", "a key saved when the app was called DeskDancer is still read")
	AiKeys.set_model(AiKeys.GEMINI, AiKeys.KIND_TEXT, "some-model")
	var resaved := ConfigFile.new()
	_check(resaved.load_encrypted_pass(AiKeys.file_path, AiKeys._password()) == OK and AiKeys.get_key(AiKeys.GEMINI) == "OLD-FAKE-KEY-9876",
		"and is kept, under today's password, when the file is next saved")
	print("  (Godot prints an error or two about a key file next: it is unreadable on purpose.)")
	UserFiles.write_text(AiKeys.file_path, "not a key file")
	AiKeys.set_key(AiKeys.ANTHROPIC, "NEW-FAKE-KEY-1111")
	_check(FileAccess.get_file_as_string(AiKeys.file_path + ".unreadable") == "not a key file" and AiKeys.get_key(AiKeys.ANTHROPIC) == "NEW-FAKE-KEY-1111",
		"a key file that cannot be read is kept before a new one is written")
	_check(AiKeys.model_choices(AiKeys.ANTHROPIC, AiKeys.KIND_TEXT).has(AiKeys.DEFAULT_MODELS["anthropic/text"]), "the built-in models are offered until a list is fetched")
	AiKeys.file_path = real_keys
	for variable: String in saved_environment.keys():
		if saved_environment[variable] != "":
			OS.set_environment(variable, saved_environment[variable])
	BuddyImporter._remove_tree(base)


func _test_hardening() -> void:
	print("Things that must not be trusted: replies, pages, options, pictures")
	# Replies from an AI provider.
	var lists := AiClient._scrubbed({"text": PackedStringArray(["model-a"]), "image": PackedStringArray()}, "KEY")
	_check(lists["text"] is PackedStringArray and (lists["text"] as PackedStringArray)[0] == "model-a", "a list of models stays a list on its way to the AI keys tab")
	var message := AiClient._scrubbed({"error": "bad key KEY-123456", "text": "you sent KEY-123456"}, "KEY-123456")
	_check(not str(message["error"]).contains("KEY-123456") and not str(message["text"]).contains("KEY-123456"), "and a key is still taken out of any message")
	_check(AiClient.parse_models_reply(AiKeys.ANTHROPIC, 200, "{\"data\": null}").has("error")
		and AiClient.parse_models_reply(AiKeys.GEMINI, 200, "{\"models\": 7}").has("error"), "a reply with no list of models in it is an error, not an empty list")
	var odd := AiClient.parse_models_reply(AiKeys.ANTHROPIC, 200, "{\"data\": [{\"id\": 7}, {\"id\": \"claude-x\"}, \"junk\"]}")
	_check(odd.get("text") is PackedStringArray and (odd["text"] as PackedStringArray).size() == 1, "entries that are not model names are passed over")

	# The help's little Markdown.
	var code := HelpPages.to_bbcode("Use `*.png` and `*.gif` files")
	_check(code.count("[code]") == 2 and not code.contains("[i]") and code.contains("*.png") and code.contains("*.gif"), "a file name in a code span is not read as italics")
	var filled := HelpPages.fill_rich(HelpPages.to_bbcode("| Buddies | {characters_folder} |\n\nIn {characters_folder}."),
		{"characters_folder": "/home/a|b/my *new* [stuff]"})
	_check(filled.count("[cell]") == 2 and filled.contains("my *new* [lb]stuff[rb]") and not filled.contains("[i]"),
		"a folder name is shown as it is, whatever characters it has")
	_check(not HelpPages.to_bbcode("[x](http://a/[img]b)").contains("[url="), "an address with a square bracket in it is not made into a link")

	# The command line.
	var missing := CommandLine.parse(PackedStringArray(["--add-character"]))
	_check(missing.problem != "" and not missing.is_batch(), "an option with its value missing is a mistake, said so: %s" % missing.problem)
	var swallowed := CommandLine.parse(PackedStringArray(["--export", "--verbose"]))
	_check(swallowed.problem != "" and swallowed.verbose, "the next option is not taken for the missing value")
	_check(CommandLine.parse(PackedStringArray(["--export", "kori", "--format", "bogus"])).problem.contains("--format"), "an unknown --format is refused")
	_check(CommandLine.parse(PackedStringArray(["--export", "kori", "--format", "GIF", "--path", "."])).problem == "", "good options have no problem")

	# Names that become file names.
	var key: String = SpritePackLoader.normalise_key("dance/../../../outside")[0]
	_check(not key.contains("/") and not key.contains(".") and not key.contains("\\"), "an animation's name can never be a path: %s" % key)
	_check(SpritePackLoader.normalise_key("Ice Skate_8x2") == ["dance_ice_skate", 8, 2], "and ordinary names are read as before")

	# A character.json that points outside its folder, or asks for the impossible.
	var pack := SCRATCH.path_join("hard/pack")
	DirAccess.make_dir_recursive_absolute(pack)
	var picture := Image.create_empty(8, 8, false, Image.FORMAT_RGBA8)
	picture.fill(Color.RED)
	picture.save_png(pack.path_join("idle.png"))
	picture.save_png(SCRATCH.path_join("hard/outside.png"))
	UserFiles.write_text(pack.path_join("character.json"), "{\"clips\": {\"walk\": {\"file\": \"../outside.png\"}}}")
	_check(SpritePackLoader.load_pack("pack", pack) is String, "a picture outside the buddy's folder is refused")
	UserFiles.write_text(pack.path_join("character.json"), "{\"clips\": {\"walk\": {\"file\": \"idle.png\", \"frames\": [[1, 0, 2147483647, 1]]}}}")
	_check(SpritePackLoader.load_pack("pack", pack) is String, "and so is a frame far outside its picture")
	var huge := PackedByteArray([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0, 0, 0, 13, 0x49, 0x48, 0x44, 0x52,
		0, 0, 0xEA, 0x60, 0, 0, 0xEA, 0x60, 1, 0, 0, 0, 0])
	_check(SpritePackLoader._png_pixels(huge) == 60000 * 60000 and SpritePackLoader._png_pixels(picture.save_png_to_buffer()) == 64,
		"a PNG's size is read from its first bytes, before it is unpacked")
	var bomb := FileAccess.open(pack.path_join("idle.png"), FileAccess.WRITE)
	bomb.store_buffer(huge)
	bomb.close()
	DirAccess.remove_absolute(pack.path_join("character.json"))
	_check(str(SpritePackLoader.read_image(pack.path_join("idle.png"))).contains("too large"), "so one that claims to be enormous is turned away at once")

	# A GIF of a few hundred bytes that asks for more memory than any buddy needs.
	var gif := PackedByteArray([0x47, 0x49, 0x46, 0x38, 0x39, 0x61, 0xE8, 0x03, 0xE8, 0x03, 0x80, 0, 0, 0, 0, 0, 255, 255, 255])
	for i in range(70):
		gif.append_array(PackedByteArray([0x2C, 0, 0, 0, 0, 1, 0, 1, 0, 0, 2, 2, 0x44, 0x01, 0]))
	gif.append(0x3B)
	var decoded: Variant = GifDecoder.decode(gif)
	_check(decoded is String and str(decoded).contains("too big"), "a GIF whose frames add up to too much is refused: %s" % (decoded if decoded is String else "decoded!"))
	BuddyImporter._remove_tree(SCRATCH.path_join("hard"))


func _test_saving() -> void:
	print("Saving settings")
	var real_file := AppSettings.file_path
	AppSettings.file_path = SCRATCH.path_join("saved_settings.json")
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	DirAccess.remove_absolute(AppSettings.file_path)

	var s := AppSettings.new()
	s.wander = false
	s.bpm = 140.0
	s.set_move_enabled("backflip", false)
	_check(s.save() == "" and FileAccess.file_exists(AppSettings.file_path) and not s.unsaved, "a change is written straight away")
	var back := AppSettings.load_from_disk()
	_check(not back.wander and is_equal_approx(back.bpm, 140.0) and not back.move_enabled("backflip") and back.auto_save,
		"and read back")

	# With automatic saving off, changes wait for "Save now".
	s.auto_save = false
	_check(s.save(true) == "" and not AppSettings.load_from_disk().auto_save, "switching automatic saving off is itself saved")
	s.gravity = false
	_check(s.save() == "" and s.unsaved and AppSettings.load_from_disk().gravity, "after that a change is only noted, not written")
	_check(s.save(true) == "" and not s.unsaved and not AppSettings.load_from_disk().gravity, "until it is saved by hand")

	s.mates[0].scale = 2.0
	s.reset_to_defaults()
	_check(s.wander and s.gravity and s.auto_save and is_equal_approx(s.bpm, 120.0) and s.move_enabled("backflip"),
		"reset puts every switch, the tempo and the moves back")
	_check(is_equal_approx(s.mates[0].scale, 2.0), "and keeps the mates as they are")

	var throwaway := AppSettings.new()
	throwaway.persist = false
	throwaway.effects = false
	DirAccess.remove_absolute(AppSettings.file_path)
	_check(throwaway.save(true) == "" and not FileAccess.file_exists(AppSettings.file_path), "a throwaway run never writes")
	var junk := FileAccess.open(AppSettings.file_path, FileAccess.WRITE)
	junk.store_string("not json {")
	junk.close()
	print("  (Godot prints an error about the settings file next: it is damaged on purpose.)")
	_check(AppSettings.load_from_disk().wander, "a damaged settings file gives the defaults")
	DirAccess.remove_absolute(AppSettings.file_path)
	AppSettings.file_path = real_file


func _test_characters_folder() -> void:
	print("Where characters are saved")
	var real_file := BuddyConfig.user_file
	BuddyConfig.user_file = SCRATCH.path_join("buddy_config.json")
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	DirAccess.remove_absolute(BuddyConfig.user_file)
	BuddyConfig.use(BuddyConfig.load_all())
	_check(BuddyConfig.uses_build_characters_folder() and BuddyConfig.current().save_folder() == "user://characters",
		"out of the box, characters are saved in the user folder")

	var mine := SCRATCH.path_join("my buddies")
	_check(BuddyConfig.set_characters_folder(mine) == "" and DirAccess.dir_exists_absolute(mine), "a folder can be chosen (and is made)")
	var config := BuddyConfig.current()
	_check(config.save_folder() == mine and not BuddyConfig.uses_build_characters_folder(), "new characters are saved there")
	_check(config.search_folders()[0] == mine and config.search_folders().has("res://characters"),
		"it is searched first, and the characters that come with the app are still found: %s" % [config.search_folders()])
	_check(BuddyConfig.load_all().save_folder() == mine, "the choice is remembered")
	_check(BuddyConfig.save_user_settings({"inbox_enabled": false}) == "" and BuddyConfig.set_characters_folder("") == ""
		and BuddyConfig.uses_build_characters_folder() and not BuddyConfig.current().inbox_enabled,
		"going back to the usual folder keeps the user's other settings")
	_check(BuddyConfig.set_characters_folder("res://characters") == "" if OS.has_feature("editor")
		else BuddyConfig.set_characters_folder("res://characters") != "", "a folder inside a finished build is refused")
	BuddyConfig.set_characters_folder("")

	DirAccess.remove_absolute(BuddyConfig.user_file)
	BuddyConfig.user_file = real_file
	var restore := BuddyConfig.new()
	restore.characters_search = PackedStringArray(["res://characters"])
	BuddyConfig.use(restore)


func _test_platform() -> void:
	print("Phones and computers")
	_check(not Platform.inside_window() and Platform.can_open_folders() and is_equal_approx(Platform.ui_scale(), 1.0),
		"a computer gets windows, folders and no scaling")
	Platform.force_inside = true
	_check(Platform.inside_window() and Platform.can_open_folders(), "--inside keeps the mates in one window, on a computer")
	Platform.force_inside = false
	_check(Platform.safe_margins(root) == [0.0, 0.0, 0.0, 0.0], "nothing to keep clear of on a computer")
	var desktop := OS.get_environment("XDG_CURRENT_DESKTOP")
	OS.set_environment("XDG_CURRENT_DESKTOP", "gamescope")
	_check(Platform.inside_window() == (OS.get_name() == "Linux"), "a Steam Deck's gaming mode keeps the mates in the app's window")
	OS.set_environment("XDG_CURRENT_DESKTOP", desktop)

	# A job on a background thread hands its result back on the main one.
	var jobs := BackgroundJobs.new()
	root.add_child(jobs)
	var got := []
	jobs.run(func() -> int: return 6 * 7, func(result: Variant) -> void: got.append(result))
	_check(jobs.busy(), "a job is running")
	var waited := 0
	while jobs.busy() and waited < 200:
		OS.delay_msec(10)
		jobs._process(0.0)
		waited += 1
	_check(got == [42] and not jobs.busy(), "and its result comes back")
	jobs.free()


## The windows are built and used without a screen, which catches mistakes in the code that
## builds them. (What they look like is for a person to judge.)
func _test_studio() -> void:
	print("Buddy Studio and the Settings page")
	var settings := AppSettings.new()
	settings.persist = false
	var changes := []
	# With no mate to open it, the Studio starts on the buddy a new mate starts as (Hana). Here it
	# is Kori instead, which has an action of its own as well as dances, for the Break reminders card.
	var default_id := BuddyConfig.current().default_character
	BuddyConfig.current().default_character = "kori"
	var studio: Node = load("res://tools/buddy_studio.tscn").instantiate()
	studio.set("hosted", true)
	studio.set("settings", settings)
	studio.connect("settings_changed", func(what: String) -> void: changes.append(what))
	root.add_child(studio)
	var tabs: TabContainer = studio.find_children("*", "TabContainer", true, false)[0]
	_check(tabs.get_tab_count() == 9 and tabs.get_tab_title(0) == "Settings" and tabs.get_tab_title(8) == "Help",
		"nine tabs, Settings first and Help last")
	var settings_tab: Control = studio.call("tab", "settings")
	_check(tabs.get_child(1).get_child_count() == 0, "the other tabs are not built until they are shown")

	# The Break reminders card lists the buddy's own dances and actions from its files: loading the
	# buddy to list them made the page slow to open on a phone.
	var studio_library: CharacterLibrary = studio.get("library")
	var acts: PackedStringArray = settings_tab.get("_break_acts")
	var act_menu: OptionButton = settings_tab.get("_break_act")
	_check(settings_tab.get("_break_id") == "kori" and acts == PackedStringArray([BreakReminders.ACT_HOP,
		BreakReminders.ACT_DANCE, "dance", "dance_brr", "dance_ice_skate", "dance_meltdown", "action_skate_off"])
		and act_menu.get_item_text(2) == "Cool Moves" and act_menu.get_item_text(6) == "Skate Off",
		"the Break reminders card offers Kori's own dances and actions: %s" % [acts])
	_check((studio_library.get("_loaded") as Dictionary).get("kori") == null, "without loading Kori to find them")
	act_menu.select(2)
	act_menu.item_selected.emit(2)
	_check(BreakReminders.settings_for(settings, "kori")["act"] == "dance" and act_menu.selected == 2,
		"its own plain dance can be picked, and stays picked")
	BreakReminders.change(settings, "kori", {"act": BreakReminders.ACT_HOP})
	BuddyConfig.current().default_character = default_id
	changes.clear()

	# Animations: a new animation takes its sheet's grid from the file name, and can show it whole.
	studio.call("select_id", "kori")
	var editor: Node = studio.call("tab", "animations")
	(editor.get("_new_name") as LineEdit).text = "dance_check"
	editor.call("_add_clip")
	_check(editor.get("_key") == "dance_check" and (editor.get("_columns") as SpinBox).value == 10
		and (editor.get("_rows") as SpinBox).value == 10 and (editor.get("_frames") as Array).size() == 100,
		"a new animation uses its sheet's grid (action_skate_off_10x10.png, the first picture, is 10 x 10)")
	_check(editor.get("_sheet") != null and not (editor.get("_show_sheet") as CheckBox).disabled,
		"and \"Show the whole picture\" has the whole picture to show")
	var picture: OptionButton = editor.get("_picture")
	var walk_index: int = (editor.get("_choices") as Array).find("walk_10x2.png")
	picture.select(walk_index)
	picture.item_selected.emit(walk_index)
	_check((editor.get("_columns") as SpinBox).value == 10 and (editor.get("_rows") as SpinBox).value == 2
		and (editor.get("_frames") as Array).size() == 20, "picking another picture takes its grid too")

	var switches := settings_tab.find_children("*", "CheckButton", true, false)
	var wander: CheckButton = null
	for switch: CheckButton in switches:
		if switch.text == Labels.text("menu.wander"):
			wander = switch
	_check(wander != null and wander.button_pressed, "the page shows the settings as they are")
	if wander != null:
		wander.button_pressed = false
	_check(not settings.wander and changes == ["wander"], "flipping a switch changes the setting and tells the app")
	var folder := ProjectSettings.globalize_path(BuddyConfig.current().save_folder())
	var shown := false
	for label: Label in settings_tab.find_children("*", "Label", true, false):
		shown = shown or StudioUI.shown_path(label) == folder
	_check(shown, "it says where characters are saved: %s" % folder)

	var kori: CharacterLibrary.CharacterInfo = (studio.get("library") as CharacterLibrary).find("kori")
	studio.call("select", kori)
	for key: String in ["buddies", "animations", "preview", "export", "ai", "keys", "labels"]:
		studio.call("show_tab", key)
		_check(studio.call("tab", key) != null and tabs.get_child(tabs.current_tab).get_child_count() == 1
			and tabs.get_child(tabs.current_tab).name == key, "the %s tab opens" % key)
	studio.call("refresh")
	_check(studio.call("selected") != null and (studio.call("selected") as CharacterLibrary.CharacterInfo).id == "kori",
		"the buddy that is picked stays picked when the list is read again")

	# The AI prompts tab is made the first time it is shown, long after Kori was picked.
	var ai_tab: Control = studio.call("tab", "ai")
	var described := false
	for box: TextEdit in ai_tab.find_children("*", "TextEdit", true, false):
		described = described or box.text.contains("ice cube")
	_check(described, "the AI prompts tab starts from the description of the buddy that is picked")
	studio.call("show_tab", "animations")
	(studio.call("tab", "animations") as Node).emit_signal("prompt_requested", kori.folder, "walk")
	var prompt := ""
	for box: TextEdit in ai_tab.find_children("*", "TextEdit", true, false):
		if box.text.contains("walk_8x1.png"):
			prompt = box.text
	_check(tabs.get_child(tabs.current_tab).name == "ai" and prompt.contains("Kori"), "the animation editor can ask for an animation's AI prompt")
	studio.free()

	# A build can leave the AI keys tab out.
	var locked := BuddyConfig.new()
	locked.characters_search = BuddyConfig.current().characters_search
	locked.allow_api_keys = false
	var usual := BuddyConfig.current()
	BuddyConfig.use(locked)
	var keyless: Node = load("res://tools/buddy_studio.tscn").instantiate()
	keyless.set("hosted", true)
	keyless.set("settings", settings)
	root.add_child(keyless)
	var keyless_tabs: TabContainer = keyless.find_children("*", "TabContainer", true, false)[0]
	keyless.call("show_tab", "labels")
	_check(keyless_tabs.get_tab_count() == 8 and keyless.call("tab", "keys") == null and keyless.call("tab", "ai") != null
		and keyless_tabs.get_tab_title(keyless_tabs.current_tab) == Labels.text("studio.tab_labels") and keyless.call("tab", "labels") != null,
		"a build with \"allow_api_keys\": false has no AI keys tab (and the other tabs still line up)")
	keyless.free()
	BuddyConfig.use(usual)

	# Compact: what a phone shows, and builds without the Studio.
	var compact: Node = load("res://tools/buddy_studio.tscn").instantiate()
	compact.set("hosted", true)
	compact.set("compact", true)
	compact.set("settings", settings)
	var closed := []
	compact.connect("close_requested", func() -> void: closed.append(true))
	root.add_child(compact)
	_check(compact.find_children("*", "TabContainer", true, false).is_empty() and compact.call("tab", "settings") != null
		and compact.call("tab", "animations") == null, "compact is the Settings page alone")
	for button: Button in compact.find_children("*", "Button", true, false):
		if button.text == Labels.text("studio.close"):
			button.pressed.emit()
	_check(closed == [true], "with a Close button")
	compact.free()

	# A build that hides Settings: its Help is the help alone.
	var help_only: Node = load("res://tools/buddy_studio.tscn").instantiate()
	help_only.set("hosted", true)
	help_only.set("compact", true)
	help_only.set("help_only", true)
	help_only.set("settings", settings)
	help_only.set("start_tab", "help")
	root.add_child(help_only)
	help_only.call("show_tab", "settings")
	_check(help_only.call("tab", "help") != null and help_only.call("tab", "settings") == null
		and help_only.find_children("*", "CheckButton", true, false).is_empty(), "Help in a build without Settings does not lead to the Settings page")
	help_only.free()


func _test_importer() -> void:
	print("Adding buddies")
	BuddyImporter._remove_tree(SCRATCH)
	var dest := SCRATCH.path_join("chars")
	var src := SCRATCH.path_join("src")
	var gif := "res://tests/fixtures/external_encoder.gif"
	var template := "res://characters/_templates/image_pack"
	var config := BuddyConfig.new()
	config.characters_search = PackedStringArray([dest, "res://characters"])
	BuddyConfig.use(config)
	var new_mode := BuddyImporter.Mode.NEW

	_check(BuddyImporter.make_id("My Cool Buddy!") == "my-cool-buddy" and BuddyImporter.make_id("??") == "", "folder names from names")
	_check(BuddyImporter.pretty("cool_cat_8x1") == "Cool Cat" and BuddyImporter.pretty("Mr Whiskers") == "Mr Whiskers", "menu names from file names")

	# A single GIF becomes a buddy whose idle animation it is.
	var one := BuddyImporter.import_files(PackedStringArray([gif]), dest, new_mode, "Gif Buddy")
	_check(one.ok and one.id == "gif-buddy" and one.display_name == "Gif Buddy", "a GIF becomes a buddy: %s" % one.summary())
	_check(FileAccess.file_exists(dest.path_join("gif-buddy/idle_6x1.png"))
		and FileAccess.file_exists(dest.path_join("gif-buddy/_originals/external_encoder.gif")), "as a sprite sheet, keeping the original")
	var loaded: Variant = SpritePackLoader.load_pack("gif-buddy", dest.path_join("gif-buddy"))
	_check(loaded is SpriteCharacter and (loaded as SpriteCharacter).get_clip("idle").frames(true).frame_count() == 6, "and it loads with all 6 frames")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()

	# What a phone's file picker hands over: an address, not a path.
	_check(BuddyImporter.kind_of(FileAccess.get_file_as_bytes(gif)) == "gif"
		and BuddyImporter.kind_of(FileAccess.get_file_as_bytes(template.path_join("sit.png"))) == "png"
		and BuddyImporter.kind_of("just some text, not a picture".to_utf8_buffer()) == "", "a file's kind is told from how it starts")
	_check(BuddyImporter.fetched_name("content://com.android.externalstorage.documents/document/primary%3ADownload%2Fmy%20cat%20walk_8x1.gif", "gif")
		== "my cat walk_8x1.gif", "a phone's address that carries the file's name keeps it")
	_check(BuddyImporter.fetched_name("content://com.android.providers.media.documents/document/image%3A1234", "png") == "buddy.png"
		and BuddyImporter.fetched_name("content://media/picker/0/photo", "jpg") == "photo.jpg", "one that is only a number becomes \"buddy\"")
	_check(BuddyImporter.fetch(gif, SCRATCH) == gif, "an ordinary path is used as it is")
	print("  (Godot may print an error about a content:// address next: there is no such file, on purpose.)")
	var unreadable := BuddyImporter.import_paths(PackedStringArray(["content://nowhere/document/1"]), dest)
	_check(unreadable.size() == 1 and not unreadable[0].ok, "an address that cannot be read is refused")

	# A character folder, twice: the second is a copy with a number.
	var first := BuddyImporter.import_folder(template, dest)[0]
	var second := BuddyImporter.import_folder(template, dest)[0]
	_check(first.ok and first.id == "image-pack" and second.ok and second.id == "image-pack-2", "a folder, and a copy beside it")
	_check(FileAccess.get_file_as_string(dest.path_join("image-pack/character.json")).contains("// Everything in this file is optional"),
		"its character.json keeps its comments")

	# A new buddy from the template keeps the comments too, and can be renamed.
	var fresh := BuddyImporter.create("Fresh Buddy", dest)
	var fresh_json := dest.path_join("fresh-buddy/character.json")
	_check(fresh.ok and SpritePackLoader.read_display_name(dest.path_join("fresh-buddy")) == "Fresh Buddy"
		and FileAccess.get_file_as_string(fresh_json).contains("// Everything"), "a new buddy from the template")
	_check(BuddyImporter.rename_character(dest.path_join("fresh-buddy"), "Renamed \"Q\"") == ""
		and SpritePackLoader.read_display_name(dest.path_join("fresh-buddy")) == "Renamed \"Q\""
		and FileAccess.get_file_as_string(fresh_json).contains("// Everything"), "renaming keeps the comments, and quotes are safe")
	_check(BuddyImporter.import_files(PackedStringArray([gif]), dest, new_mode, "Remix").id == "remix-2", "the built-in character's name is never taken")

	# Updating: a GIF replaces one animation, and everything else stays.
	var pack := dest.path_join("image-pack")
	var added := BuddyImporter.add_files(pack, PackedStringArray([gif]), "walk")
	var manifest := BuddyImporter.read_manifest(pack)
	_check(added.ok and manifest["clips"]["walk"]["file"] == "walk_6x1.png" and manifest["name"] == "My Character",
		"add sprites: the walk now uses the new pictures, the name is kept")
	var updated: Variant = SpritePackLoader.load_pack("image-pack", pack)
	_check(updated is SpriteCharacter and (updated as SpriteCharacter).get_clip("walk").frames(true).frame_count() == 6
		and (updated as SpriteCharacter).has_clip("dance_groove"), "the new walk plays, the other animations are still there")
	if updated is SpriteCharacter:
		(updated as SpriteCharacter).close()
	var odd := dest.path_join("Odd_Name")
	DirAccess.make_dir_recursive_absolute(odd)
	DirAccess.copy_absolute(ProjectSettings.globalize_path(template.path_join("sit.png")), ProjectSettings.globalize_path(odd.path_join("idle.png")))
	_check(BuddyImporter.add_files(odd, PackedStringArray([gif])).folder == odd, "adding sprites uses the folder as it is named")

	DirAccess.make_dir_recursive_absolute(src.path_join("image-pack"))
	DirAccess.copy_absolute(ProjectSettings.globalize_path(gif), ProjectSettings.globalize_path(src.path_join("image-pack/sit.gif")))
	var update := BuddyImporter.import_folder(src.path_join("image-pack"), dest, BuddyImporter.Mode.UPDATE)[0]
	manifest = BuddyImporter.read_manifest(pack)
	_check(update.ok and update.id == "image-pack" and manifest["clips"].has("sit") and manifest["clips"].has("dance_groove"),
		"a folder of the same name updates the buddy")
	var replace := BuddyImporter.import_folder(src.path_join("image-pack"), dest, BuddyImporter.Mode.REPLACE)[0]
	_check(replace.ok and not FileAccess.file_exists(pack.path_join("walk_8x1.png")) and FileAccess.file_exists(pack.path_join("sit_6x1.png")),
		"or replaces it")

	# A .zip, with an entry that tries to escape.
	var zip_path := SCRATCH.path_join("zippy.zip")
	var packer := ZIPPacker.new()
	packer.open(zip_path)
	packer.start_file("Zippy/idle.png")
	packer.write_file(FileAccess.get_file_as_bytes(template.path_join("sit.png")))
	packer.close_file()
	packer.start_file("../evil.png")
	packer.write_file(PackedByteArray([1, 2, 3]))
	packer.close_file()
	packer.close()
	var zipped := BuddyImporter.import_zip(zip_path, dest)
	_check(zipped.size() == 1 and zipped[0].ok and zipped[0].id == "zippy", "a .zip of a buddy folder")
	_check(not FileAccess.file_exists("user://evil.png") and not FileAccess.file_exists(SCRATCH.path_join("evil.png"))
		and not zipped[0].notes.is_empty(), "an entry pointing outside the .zip is skipped, and said so")

	# A download with more than pictures in it: only the pictures are taken.
	var sneaky_path := SCRATCH.path_join("sneaky.zip")
	packer = ZIPPacker.new()
	packer.open(sneaky_path)
	for entry: String in ["Sneaky/idle.png", "Sneaky/character.gd", "Sneaky/scene.tscn", "Sneaky/notes.txt"]:
		packer.start_file(entry)
		packer.write_file(FileAccess.get_file_as_bytes(template.path_join("sit.png")) if entry.ends_with(".png") else "extends Node".to_utf8_buffer())
		packer.close_file()
	packer.close()
	var sneaky := BuddyImporter.import_zip(sneaky_path, dest)
	_check(sneaky.size() == 1 and sneaky[0].ok and FileAccess.file_exists(dest.path_join("sneaky/idle.png"))
		and FileAccess.file_exists(dest.path_join("sneaky/notes.txt")) and not FileAccess.file_exists(dest.path_join("sneaky/character.gd"))
		and not FileAccess.file_exists(dest.path_join("sneaky/scene.tscn")) and "\n".join(sneaky[0].notes).contains("character.gd"),
		"scripts and scenes in a download are left out, and said so")

	# A new buddy never takes the place of one that comes with the app.
	DirAccess.make_dir_recursive_absolute(src)
	DirAccess.copy_absolute(ProjectSettings.globalize_path(template.path_join("sit.png")), ProjectSettings.globalize_path(src.path_join("kori.png")))
	var namesake := BuddyImporter.import_files(PackedStringArray([src.path_join("kori.png")]), dest, new_mode)
	_check(namesake.ok and namesake.id == "kori-2", "a new buddy called like one that comes with the app gets its own name: %s" % namesake.id)

	# New pictures for an animation replace the old ones, whatever the files are called.
	var walker := src.path_join("walker")
	DirAccess.make_dir_recursive_absolute(walker)
	var strip := Image.create_empty(64, 32, false, Image.FORMAT_RGBA8)
	strip.fill(Color.BLUE)
	strip.save_png(walker.path_join("idle.png"))
	strip.save_png(walker.path_join("walk_2x1.png"))
	var walker_first := BuddyImporter.import_folder(walker, dest)[0]
	DirAccess.remove_absolute(walker.path_join("walk_2x1.png"))
	strip.save_png(walker.path_join("walk_4x1.png"))
	var walker_again := BuddyImporter.import_folder(walker, dest, BuddyImporter.Mode.UPDATE)[0]
	var walker_pack: Variant = SpritePackLoader.load_pack("walker", dest.path_join("walker"))
	_check(walker_first.ok and walker_again.ok and walker_pack is SpriteCharacter
		and (walker_pack as SpriteCharacter).get_clip("walk").frames(true).frame_count() == 4
		and not FileAccess.file_exists(dest.path_join("walker/walk_2x1.png")), "an update with a differently named picture really uses the new one")
	if walker_pack is SpriteCharacter:
		(walker_pack as SpriteCharacter).close()

	# A character pack: a shipped character's folder, zipped as the automatic build zips it,
	# installs into a build that was made without it.
	var pack_zip := SCRATCH.path_join("Lark.zip")
	packer = ZIPPacker.new()
	packer.open(pack_zip)
	for file in SpritePackLoader.list_files("res://characters/lark"):
		if file.get_extension() != "import":
			packer.start_file("lark/" + file)
			packer.write_file(FileAccess.get_file_as_bytes("res://characters/lark".path_join(file)))
			packer.close_file()
	packer.close()
	var added_pack := BuddyImporter.import_zip(pack_zip, dest)
	var installed: Variant = SpritePackLoader.load_pack("lark", dest.path_join(added_pack[0].id)) if added_pack.size() == 1 and added_pack[0].ok else null
	_check(installed is SpriteCharacter and (installed as SpriteCharacter).clip_names().size() == 15
		and (installed as SpriteCharacter).get_clip("idle").frames(true).frame_count() == 60,
		"a character pack (a shipped character, zipped) installs with every animation: %s" % (added_pack[0].summary() if added_pack.size() == 1 else "nothing"))
	if installed is SpriteCharacter:
		(installed as SpriteCharacter).close()

	# Things that go wrong leave nothing behind.
	DirAccess.make_dir_recursive_absolute(src.path_join("broken"))
	var junk := FileAccess.open(src.path_join("broken/idle.png"), FileAccess.WRITE)
	junk.store_string("not a picture")
	junk.close()
	print("  (Godot prints a few errors about 'idle.png' next: that damaged picture is on purpose.)")
	var broken := BuddyImporter.import_folder(src.path_join("broken"), dest)[0]
	_check(not broken.ok and not DirAccess.dir_exists_absolute(dest.path_join("broken")), "a damaged picture is refused: %s" % broken.error)
	DirAccess.make_dir_recursive_absolute(src.path_join("empty"))
	_check(not BuddyImporter.import_folder(src.path_join("empty"), dest)[0].ok, "a folder with no pictures is refused")
	var leftovers := 0
	for sub in DirAccess.get_directories_at(dest):
		if sub.begins_with("."):
			leftovers += 1
	_check(leftovers == 0, "no staging folders are left behind")

	# The inbox.
	var inbox := SCRATCH.path_join("inbox")
	DirAccess.make_dir_recursive_absolute(inbox)
	DirAccess.copy_absolute(ProjectSettings.globalize_path(gif), ProjectSettings.globalize_path(inbox.path_join("inboxy.gif")))
	_check(BuddyImporter.process_inbox(inbox, dest).is_empty(), "something still arriving is left for later")
	_check(BuddyImporter.settling_in_inbox(inbox) == 1, "and counted as still arriving (--import-inbox waits for it)")
	OS.delay_msec((BuddyImporter.SETTLE_SECONDS + 1) * 1000)
	var arrived := BuddyImporter.process_inbox(inbox, dest)
	_check(arrived.size() == 1 and arrived[0].ok and arrived[0].id == "inboxy"
		and FileAccess.file_exists(inbox.path_join("_done/inboxy.gif")), "the inbox adds it and moves it to _done")

	# The library finds them all.
	var library := CharacterLibrary.new()
	library.folders = PackedStringArray([dest, "res://characters"])
	library.scan()
	_check(library.find("gif-buddy") != null and library.find("zippy") != null and library.find("inboxy") != null
		and library.find("kori") != null, "the library lists the new buddies with the bundled ones")
	library.close_all()

	var restore := BuddyConfig.new()
	restore.characters_search = PackedStringArray(["res://characters"])
	BuddyConfig.use(restore)
	BuddyImporter._remove_tree(SCRATCH)
	_check(not DirAccess.dir_exists_absolute(SCRATCH), "the scratch folder is cleaned up")


# ---- Steam, achievements, and the rest of what a store release needs ------------------------

## What the app takes from Godot 4.8: a controller does nothing while another program has the
## focus, and a mistyped search in Buddy Studio still finds what was meant (FuzzySearch).
## Godot 4.8 fits a label's text to its place (see StudioUI.fit_text): a caption in a form that
## is too long gets smaller text rather than being cut off, and a short one keeps its size.
## Godot does that as it draws, so this is looked at a few frames later (_finish_text_fit).
func _start_text_fit() -> void:
	_fit_form = VBoxContainer.new()
	_fit_form.theme = StudioUI.make_theme()
	root.add_child(_fit_form)
	StudioUI.field(_fit_form, "Wander", SpinBox.new())
	StudioUI.field(_fit_form, "Size of every window and menu", LineEdit.new())
	StudioUI.field(_fit_form, "A caption much, much too long for the room a form gives it", LineEdit.new())


func _finish_text_fit() -> void:
	print("Godot 4.8: text too long for its place gets smaller")
	var sizes: Array[int] = []
	var normal := 0
	for row in _fit_form.get_children():
		var caption := row.get_child(0) as Label
		sizes.append(caption.get_rendered_font_size())
		normal = caption.maximum_font_size
	_check(sizes[0] == normal, "a short caption keeps the normal size, even beside a taller field: %d (normal %d)" % [sizes[0], normal])
	_check(sizes[1] < normal and sizes[1] > StudioUI.SMALLEST_TEXT_SIZE,
		"a longer one is made smaller to fit, rather than cut off: %d" % sizes[1])
	_check(sizes[2] == StudioUI.SMALLEST_TEXT_SIZE, "one far too long goes no smaller than %d (and is cut off): %d" % [
		StudioUI.SMALLEST_TEXT_SIZE, sizes[2]])
	_fit_form.free()


func _test_godot_48() -> void:
	print("Godot 4.8")
	_check(ProjectSettings.get_setting("input_devices/joypads/ignore_joypad_on_unfocused_application") == true,
		"a controller does nothing to the app while another program has the focus (a game played with a gamepad)")
	# On a computer, buddies run all day: Godot's default keeps the screen on, and on Windows the
	# computer awake too, for as long as the app runs.
	_check(ProjectSettings.get_setting("display/window/energy_saving/keep_screen_on") == false,
		"the screen may still turn off, and the computer sleep, while the buddies run")
	# (On a phone the room is only in front while someone looks at it, and the screen is kept on only
	# then, as for a game or a video: Android's FLAG_KEEP_SCREEN_ON holds only while it is in front.)
	_check(ProjectSettings.get_setting_with_override_and_custom_features("display/window/energy_saving/keep_screen_on",
		PackedStringArray(["mobile"])) == true, "but a phone keeps the room lit while it is in front")
	_check(ProjectSettings.get_setting("display/window/size/enable_toggle_fullscreen_shortcut") == false,
		"Alt+Enter does not make the app's window full screen (on by default from Godot 4.8)")
	_check(int(ProjectSettings.get_setting("rendering/gl_compatibility/item_buffer_size")) == 1024,
		"the 2D drawing buffers are sized for small windows (1024 items, not 16384)")
	var words := PackedStringArray(["dance", "dances", "shortcut", "export", "inbox", "wander"])
	_check(StudioUI.closest("dnace", words)[0] == "dance" and StudioUI.closest("zzzz", words).is_empty(),
		"the closest word to a typo is found, and nothing for gibberish")
	_check(StudioUI.corrected("exprot the inbx", words) == "export the inbox" and StudioUI.corrected("dance", words) == "",
		"each mistyped word is corrected, short ones are left, and a search with no typo is left alone")
	# A stand-in for Buddy Studio, with the one property the tabs read from it.
	var studio_script := GDScript.new()
	studio_script.source_code = "extends Node\nvar compact := false\n"
	studio_script.reload()
	var studio := Node.new()
	studio.set_script(studio_script)
	var help: Node = load("res://tools/studio/help_tab.gd").new()
	help.call("setup", studio)
	help.call("_filter", "dnace")
	var found: Array = help.get("_visible_pages")
	var note: Label = help.get("_empty")
	_check(not found.is_empty() and note.visible and note.text.contains("dance"),
		"the help, searched for \"dnace\", shows the pages about dancing and says so: %s" % note.text)
	help.call("_filter", "zzzz")
	_check((help.get("_visible_pages") as Array).is_empty() and note.text == Labels.text("studio.help_none"),
		"and for gibberish says no page mentions it")
	var labels: Node = load("res://tools/studio/labels_tab.gd").new()
	labels.call("setup", studio)
	(labels.get("_filter") as LineEdit).text = "menu." + "qiut"  # (two parts, so it is not taken for a label)
	labels.call("_fill")
	var tree: Tree = labels.get("_tree")
	var first := tree.get_root().get_first_child()
	_check(first != null and first.get_text(0) == "menu.quit" and (labels.get("_guessed") as Label).visible,
		"the Labels tab, filtered by \"menu.qiut\", lists menu.quit and says why")
	help.free()
	labels.free()
	studio.free()


func _test_frame_rate() -> void:
	print("Frame rate")
	var s := AppSettings.new()
	_check(s.fps_limit() == 60, "60 frames a second to begin with (a buddy is on screen all day)")
	AppSettings.file_path = SCRATCH.path_join("fps_settings.json")
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	s.fps = 30
	s.save(true)
	_check(AppSettings.load_from_disk().fps == 30, "the frame rate is saved")
	BuddyConfig.write_json(AppSettings.file_path, {"fps": 47})
	_check(AppSettings.load_from_disk().fps == 60, "a frame rate that is not offered is ignored")
	s.reset_to_defaults()
	_check(s.fps == 60, "Reset to defaults puts it back")
	AppSettings.file_path = "user://settings.json"


## The app plays no sound, so its audio driver is Godot's "Dummy": no sound output is kept open,
## and no mixing thread wakes up every millisecond all day. The driver has to follow the sounds:
## under "Dummy" nothing is heard (in the editor either), and the real driver costs CPU all day
## when nothing plays. So the day something plays sound, this fails until audio/driver/driver is
## set back to its default (Project Settings > Audio > Driver, with Advanced Settings on).
## Android keeps its own driver either way (audio/driver/driver.android): with "Dummy", the app on
## the automatic build's emulated phone stopped answering touches.
func _test_sound() -> void:
	print("Sound")
	var driver := str(ProjectSettings.get_setting("audio/driver/driver"))
	var sounds := _sound_users("res://")
	if sounds.is_empty():
		_check(driver == "Dummy", "nothing plays sound, so the audio driver is \"Dummy\" (it is \"%s\")" % driver)
	else:
		var named := ", ".join(sounds.slice(0, 3)) + ("" if sounds.size() <= 3 else " and %d more" % (sounds.size() - 3))
		_check(driver != "Dummy", "something plays sound (%s), so the audio driver is a real one, not \"Dummy\" (it is \"%s\")" % [named, driver])


## The sound files under [param dir], and the scripts and scenes that use Godot's audio classes
## outside comments. Hidden folders and the tests are skipped.
func _sound_users(dir: String) -> PackedStringArray:
	var out := PackedStringArray()
	var access := DirAccess.open(dir)
	if access == null:
		return out
	var audio := RegEx.create_from_string("(?m)^[^#\\n]*\\bAudio(?:Stream|Server)")
	for file in access.get_files():
		var path := dir.path_join(file)
		var ext := file.get_extension().to_lower()
		if ext in ["ogg", "wav", "mp3"] or (ext in ["gd", "tscn", "tres"] and audio.search(FileAccess.get_file_as_string(path)) != null):
			out.append(path)
	for sub in access.get_directories():
		if not sub.begins_with(".") and dir.path_join(sub) != "res://tests":
			out.append_array(_sound_users(dir.path_join(sub)))
	return out


## Stands in for the GodotSteam singleton: the same method and signal names, and it remembers
## what it was asked.
class FakeSteam:
	extends Object
	signal item_created(result: int, file_id: int, accept_tos: bool)
	signal item_updated(result: int, accept_tos: bool)
	signal item_installed(app_id: int, file_id: int)
	var app := 0
	var stats_arrived := true
	var achieved := {}
	var stats := {}
	var presence := {}
	var stores := 0
	var log: Array = []
	var subscribed: Array = []
	var installed := {}  # file id -> folder
	var next_item := 999

	func restartAppIfNecessary(app_id: int) -> bool:
		log.append("restart %d" % app_id)
		return true
	func steamInitEx(app_id: int = 0, embed_callbacks: bool = false) -> Dictionary:
		log.append("init %d %s" % [app_id, embed_callbacks])
		app = app_id
		return {"status": 0, "verbal": "Steamworks active."}
	func getAppID() -> int:
		return app
	func run_callbacks() -> void:
		pass
	func setAchievement(api_name: String) -> bool:
		if not stats_arrived:
			return false
		achieved[api_name] = true
		return true
	## DLC App IDs this pretend player owns and has installed.
	var dlcs := {}
	func isDLCInstalled(dlc_id: int) -> bool:
		return dlcs.has(dlc_id)
	func getAchievement(api_name: String) -> Dictionary:
		return {"ret": true, "achieved": achieved.has(api_name)}
	func storeStats() -> bool:
		stores += 1
		return true
	func setStatInt(api_name: String, value: int) -> bool:
		stats[api_name] = value
		return true
	func getStatInt(api_name: String) -> int:
		return int(stats.get(api_name, 0))
	func setRichPresence(key: String, value: String) -> bool:
		presence[key] = value
		return true
	func getSubscribedItems() -> Array:
		return subscribed
	func getItemState(file_id: int) -> int:
		return SteamService.ITEM_SUBSCRIBED | (SteamService.ITEM_INSTALLED if installed.has(file_id) else 0)
	func getItemInstallInfo(file_id: int) -> Dictionary:
		return {"ret": true, "size": 1, "folder": installed[file_id], "timestamp": 0}
	func downloadItem(file_id: int, high_priority: bool) -> bool:
		log.append("download %d" % file_id)
		return true
	func createItem(app_id: int, file_type: int) -> void:
		log.append("create %d %d" % [app_id, file_type])
		item_created.emit(SteamService.RESULT_OK, next_item, false)
	func startItemUpdate(app_id: int, file_id: int) -> int:
		log.append("update %d" % file_id)
		return 77
	func setItemTitle(handle: int, title: String) -> bool:
		log.append("title " + title)
		return true
	func setItemDescription(handle: int, description: String) -> bool:
		return true
	func setItemVisibility(handle: int, visibility: int) -> bool:
		log.append("visibility %d" % visibility)
		return true
	func setItemTags(handle: int, tags: Array) -> bool:
		return true
	func setItemContent(handle: int, folder: String) -> bool:
		log.append("content " + folder.get_file())
		return DirAccess.dir_exists_absolute(folder)
	func setItemPreview(handle: int, file: String) -> bool:
		return FileAccess.file_exists(file)
	func submitItemUpdate(handle: int, note: String) -> void:
		log.append("submit " + note)
		item_updated.emit(SteamService.RESULT_OK, true)
	func getItemUpdateProgress(handle: int) -> Dictionary:
		return {"status": 0, "processed": 1, "total": 2}


## The older GodotSteam start-up call, whose first argument was "retrieve_stats".
class OldSteam:
	extends Object
	var got: Array = []
	var app := 0
	func steamInit(retrieve_stats: bool = true, app_id: int = 0, embed_callbacks: bool = false) -> Dictionary:
		got = [retrieve_stats, app_id, embed_callbacks]
		app = app_id
		return {"status": 1, "verbal": "Steamworks active."}
	func getAppID() -> int:
		return app


func _test_achievements() -> void:
	print("Achievements")
	Achievements.save_path = SCRATCH.path_join("achievements.json")
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	DirAccess.remove_absolute(Achievements.save_path)
	var a := Achievements.load_all()
	var counters := ["pokes", "wake_ups", "dances", "moves_seen", "own_dances", "throws", "naps", "parties",
		"most_mates", "characters_seen", "minutes", "buddies_made", "exports", "workshop_shares", "workshop_buddies",
		"pets", "treats", "treats_seen", "full_ups", "dizzies", "seek_finds", "seek_first_tries", "mate_seeks",
		"fishing_trips", "catches", "boots", "coins", "perches"]
	var ids := {}
	var unknown := PackedStringArray()
	for d in a.definitions:
		ids[d.id] = true
		if not counters.has(d.stat):
			unknown.append(d.stat)
	_check(a.definitions.size() == 37 and ids.size() == 37, "37 achievements, each with an id of its own")
	_check(unknown.is_empty(), "every achievement counts something the app counts: %s" % [unknown])
	var full := -1
	for d in a.definitions:
		if d.id == "FULL_REPERTOIRE":
			full = d.goal
	_check(full == Moves.all().size(), "Full Repertoire asks for every built-in move")
	# The long goals ask for no more than the buddies that ship can give.
	var bundled := CharacterLibrary.new()
	bundled.workshop = []
	bundled.scan()
	var own_dances := 0
	for info in bundled.available():
		own_dances += bundled.load_character(info.id).dance_clips.size()
	bundled.close_all()
	var goals := {}
	for d in a.definitions:
		goals[d.id] = d.goal
	_check(goals.get("THE_WHOLE_GANG", 0) <= bundled.available().size() and goals.get("SHOWSTOPPER", 0) <= own_dances,
		"The Whole Gang and Showstopper can be had with the buddies that ship (%d characters, %d dances of their own)" % [
			bundled.available().size(), own_dances])
	for stat in a.steam_stats:
		if not counters.has(stat):
			_check(false, "Steam stat %s is a counter" % stat)

	var got: Array = []
	a.unlocked.connect(func(d: Achievements.Definition) -> void: got.append(d.id))
	a.add("pokes")
	_check(a.is_unlocked("HELLO_THERE") and got == ["HELLO_THERE"], "one click unlocks Hello There, and says so")
	a.add("pokes", 498)
	_check(not a.is_unlocked("BEST_FRIENDS") and a.value("pokes") == 499, "499 clicks are not yet 500")
	a.add("pokes")
	_check(a.is_unlocked("BEST_FRIENDS") and got.size() == 2, "500 are")
	a.saw("moves_seen", "bounce")
	a.saw("moves_seen", "bounce")
	_check(a.value("moves_seen") == 1, "a move seen twice counts once")
	a.at_least("most_mates", 3)
	a.at_least("most_mates", 2)
	_check(a.value("most_mates") == 3 and a.is_unlocked("FULL_HOUSE"), "the most mates at once is kept")
	a.add("workshop_shares")
	_check(not a.is_unlocked("SHARING_IS_CARING") and _shown_on_a_desktop(a).size() == 35,
		"without Steam the Workshop achievements are neither given nor shown")
	_check(a.unlocked_count() == 3, "three unlocked so far")
	_check(a.save() == "" and FileAccess.file_exists(Achievements.save_path), "progress is saved")
	var again := Achievements.load_all()
	_check(again.is_unlocked("BEST_FRIENDS") and again.value("pokes") == 500 and again.value("moves_seen") == 1,
		"and read back")
	again.saw("moves_seen", "bounce")
	_check(again.value("moves_seen") == 1, "moves seen before are remembered")
	# A higher count from Steam (moves seen on another computer) is not lowered by a new one here.
	var synced := Achievements.load_all()
	synced.persist = false
	synced.at_least("moves_seen", 7)
	synced.saw("moves_seen", "sway")
	_check(synced.value("moves_seen") == 7, "a count from Steam is never lowered by one seen here: %d" % synced.value("moves_seen"))
	var off := Achievements.load_all()
	off.enabled = false
	off.add("dances")
	_check(off.value("dances") == 0, "switched off, nothing counts")

	# What a mate does reaches the app as events.
	var clock := BeatClock.new()
	var settings := AppSettings.new()
	settings.persist = false
	var library := CharacterLibrary.new()
	library.scan()
	var brain := MateBrain.new(clock, Conductor.new(clock), settings, library.load_character("kori"))
	var events: Array = []
	brain.happened.connect(func(what: String, detail: String) -> void: events.append([what, detail]))
	brain.height = 150.0
	brain.right_x = 1600.0
	brain.floor_y = 900.0
	brain.place(800.0, 900.0)
	brain.sleep()
	brain.poke()
	var moves: Array[DanceMove] = [Moves.find("bounce")]
	brain.start_dance(moves)
	brain.update(1.0 / 60.0)
	_check(events.has(["nap", ""]) and events.has(["poke", ""]) and events.has(["wake_up", ""]) and events.has(["dance", ""])
		and events.has(["move", "bounce"]), "a mate tells the app when it naps, is clicked, wakes and dances: %s" % [events])
	library.close_all()


## The GodotSteam in addons/godotsteam (the real one) has every method app/steam.gd calls, each
## taking the number of arguments it is given there, and every signal it listens to. The app calls
## GodotSteam by name and quietly does without what is missing, so a method a new GodotSteam
## renamed would otherwise only show as a Steam feature that does nothing. Steam is not started.
func _check_godotsteam_api() -> void:
	var steam := Engine.get_singleton("Steam")
	var methods := {}
	for entry: Dictionary in steam.get_method_list():
		methods[entry["name"]] = entry
	var source := FileAccess.get_file_as_string("res://app/steam.gd")
	# Asked for only when an older GodotSteam has it (Steam has sent the player's stats by
	# itself since Steamworks SDK 1.61).
	var only_older := ["requestCurrentStats"]
	var problems := PackedStringArray()
	var calls := 0
	for found in RegEx.create_from_string("_(call|has)\\(\"([A-Za-z_]+)\"").search_all(source):
		var name := found.get_string(2)
		if not methods.has(name):
			if not name in only_older:
				problems.append("no %s()" % name)
			continue
		if found.get_string(1) != "call":
			continue
		calls += 1
		var given := 0
		var rest := source.substr(found.get_end(), 3)
		if rest.begins_with(", ["):
			given = _items_in(source, found.get_end() + 2)
		var takes: int = (methods[name]["args"] as Array).size()
		var optional: int = (methods[name]["default_args"] as Array).size()
		if given < takes - optional or given > takes:
			problems.append("%s() is given %d arguments but takes %d to %d" % [name, given, takes - optional, takes])
	for found in RegEx.create_from_string("_connect\\(\"([a-z_]+)\"").search_all(source):
		if not steam.has_signal(found.get_string(1)):
			problems.append("no signal " + found.get_string(1))
	_check(problems.is_empty() and calls >= 20,
		"the GodotSteam in addons/godotsteam has all %d calls and the signals the app uses, with their arguments%s" % [
			calls, (": " + ", ".join(problems)) if not problems.is_empty() else ""])
	var missing := PackedStringArray()
	for file in ["win64/libgodotsteam.windows.template_release.x86_64.dll", "win64/steam_api64.dll",
			"linux64/libgodotsteam.linux.template_release.x86_64.so", "linux64/libsteam_api.so",
			"osx/libgodotsteam.macos.template_release.universal.dylib", "osx/libsteam_api.dylib", "license.md"]:
		if not FileAccess.file_exists("res://addons/godotsteam/" + file):
			missing.append(file)
	_check(missing.is_empty(), "and it has the libraries for Windows, Linux and macOS, with Valve's Steam API for each%s" % (
		(": missing " + ", ".join(missing)) if not missing.is_empty() else ""))


## How many items the array literal at [param from] (its "[") in [param source] holds.
static func _items_in(source: String, from: int) -> int:
	var depth := 0
	var commas := 0
	var empty := true
	var quote := ""
	for i in range(from, source.length()):
		var c := source[i]
		if quote != "":
			if c == quote and source[i - 1] != "\\":
				quote = ""
			continue
		match c:
			"\"", "'":
				quote = c
				empty = false
			"[", "(", "{":
				depth += 1
				if depth > 1:
					empty = false
			"]", ")", "}":
				depth -= 1
				if depth == 0:
					return 0 if empty else commas + 1
			",":
				if depth == 1:
					commas += 1
			" ", "\t", "\n":
				pass
			_:
				empty = false
	return -1


# ---- Features, petting and treats -----------------------------------------------------------

## Builds [param stage]'s right-click menu without showing it, and returns the text of every item
## in it and in its submenus.
func _menu_texts(stage: MateStage) -> PackedStringArray:
	var menu := MateMenu.new(stage)
	var popup: PopupMenu = menu.call("_new_menu")
	menu.set("_popup", popup)
	menu.call("_build")
	var texts := PackedStringArray()
	var todo: Array[PopupMenu] = [popup]
	while not todo.is_empty():
		var each: PopupMenu = todo.pop_back()
		for i in range(each.item_count):
			texts.append(each.get_item_text(i))
			var sub := each.get_item_submenu_node(i)
			if sub != null:
				todo.append(sub)
	menu.forget()
	popup.free()
	return texts


## The text of the items in the submenu of [param stage]'s right-click menu called [param name].
func _submenu_texts(stage: MateStage, name: String) -> PackedStringArray:
	var menu := MateMenu.new(stage)
	var popup: PopupMenu = menu.call("_new_menu")
	menu.set("_popup", popup)
	menu.call("_build")
	var texts := PackedStringArray()
	var todo: Array[PopupMenu] = [popup]
	while not todo.is_empty():
		var each: PopupMenu = todo.pop_back()
		for i in range(each.item_count):
			var sub := each.get_item_submenu_node(i)
			if sub == null:
				continue
			if each.get_item_text(i) == name:
				for k in range(sub.item_count):
					texts.append(sub.get_item_text(k))
			todo.append(sub)
	menu.forget()
	popup.free()
	return texts


## The id of the item [param item] in the submenu called [param submenu] of the mate's menu
## [param popup], as a click on it would give it to the menu; -1 if there is none.
func _submenu_item_id(popup: PopupMenu, submenu: String, item: String) -> int:
	for i in range(popup.item_count):
		var sub := popup.get_item_submenu_node(i)
		if sub != null and popup.get_item_text(i) == submenu:
			for k in range(sub.item_count):
				if sub.get_item_text(k) == item:
					return sub.get_item_id(k)
	return -1


## A build with [param off] left out (feature ids).
func _build_without(off: Array) -> BuddyConfig:
	var config := BuddyConfig.new()
	config.characters_search = PackedStringArray(["res://characters"])
	var features := {}
	for id: String in off:
		features[id] = false
	config.apply({"features": features})
	return config


func _test_features() -> void:
	print("Features: what a build has, and what the player switched off")
	# The list itself.
	var ids := {}
	var problems := PackedStringArray()
	for f in Features.all():
		if ids.has(f.id) or f.description == "":
			problems.append(f.id)
		ids[f.id] = true
		if f.player_switch != "":
			if not AppSettings.SWITCHES.has(f.player_switch) or not Labels.DEFAULTS.has(f.label_key) \
					or not Labels.DEFAULTS.has("settings.%s_note" % f.id):
				problems.append("%s (its switch, label or note)" % f.id)
		if f.config_key != "" and not BuddyConfig.new().to_dict().has(f.config_key):
			problems.append("%s (no %s in BuddyConfig)" % [f.id, f.config_key])
	for treat: String in MateBrain.TREATS:
		if not Labels.DEFAULTS.has("menu.treat_%s" % treat):
			problems.append("menu.treat_%s" % treat)
	_check(problems.is_empty() and Features.find("feeding") != null and Features.find("flying") == null,
		"every feature has a name of its own, a description, and a switch, label and note where players can switch it: %s" % [problems])
	var shipped: Dictionary = BuddyConfig.read_json_object(BuddyConfig.PROJECT_FILE).get("features", {})
	var listed := shipped.keys()
	listed.sort()
	var wanted := Features.defaults().keys()
	wanted.sort()
	_check(listed == wanted and not shipped.values().has(false), "config/buddy_config.json lists every feature, each on: %s" % [listed])

	# Out of the box: everything is in the build and on.
	var plain := BuddyConfig.new()
	var settings := AppSettings.new()
	settings.persist = false
	var all_on := true
	for f in Features.all():
		all_on = all_on and Features.in_build(f.id, plain) and Features.on(f.id, settings, plain)
	_check(all_on and settings.petting and settings.feeding and settings.moods, "out of the box every feature is in the build, and on")
	_check(not Features.in_build("flying", plain) and not Features.on("flying", settings, plain), "a feature there is none of is never on")

	# The build's layer wins over the player's.
	var no_treats := _build_without(["feeding"])
	_check(not Features.in_build("feeding", no_treats) and not Features.on("feeding", settings, no_treats)
		and Features.on("petting", settings, no_treats), "a build without treats has none, whatever the player says, and still has petting")
	var shown := PackedStringArray()
	for f in Features.player_switches(no_treats):
		shown.append(f.id)
	_check(shown == PackedStringArray(["petting", "moods", "stick", "bed", "trampoline", "hide_and_seek", "hide_and_seek_mates",
		"racing", "fishing", "perching"]), "and offers the player no switch for them: %s" % [shown])
	# The player's layer, inside what the build allows.
	settings.feeding = false
	shown.clear()
	for f in Features.player_switches(plain):
		shown.append(f.id)
	_check(Features.in_build("feeding", plain) and not Features.on("feeding", settings, plain)
		and shown == PackedStringArray(["petting", "feeding", "moods", "stick", "bed", "trampoline", "hide_and_seek",
			"hide_and_seek_mates", "racing", "fishing", "perching"]),
		"the player can switch treats off, and the switch stays on the page to switch them on again")
	settings.reset_to_defaults()
	_check(settings.feeding and settings.to_dict().get("feeding") == true and settings.to_dict().has("moods"),
		"the player's switches are saved with the other settings, and Reset to defaults puts them back")
	settings.apply({"petting": false, "moods": "no"})
	_check(not settings.petting and settings.moods, "and read back (a value of the wrong kind is left alone)")

	# What a hand-written file can say.
	var hand := BuddyConfig.new()
	hand.apply({"features": {"moods": false, "flying": true, "petting": 5, "feeding": "nonsense",
		"achievements": false, "break_reminders": " steam_dlc:42 "}})
	_check(not Features.in_build("moods", hand) and Features.in_build("petting", hand) and Features.in_build("feeding", hand)
		and not hand.features.has("flying") and hand.features["break_reminders"] == "steam_dlc:42",
		"unknown features and values that are not true, false or \"unlocker:value\" are ignored")
	_check(not hand.achievements and not Features.in_build("achievements", hand),
		"an older switch can be named by its feature too (\"achievements\": false)")
	var older := BuddyConfig.new()
	older.apply({"allow_api_keys": false, "inbox_enabled": false})
	_check(not Features.in_build("api_keys", older) and not Features.in_build("inbox", older) and Features.in_build("dropped_files", older),
		"the older switches are features: \"allow_api_keys\" and \"inbox_enabled\" still say whether the build has them")
	_check(BuddyConfig.new().to_dict()["features"] == Features.defaults(), "the build's features are among its settings")

	# Features are the build's to give: a file the player can write takes them away, never gives them.
	var store := BuddyConfig.new()
	store.apply({"allow_api_keys": false, "features": {"feeding": false, "moods": "steam_dlc:7"}})
	store.apply({"allow_api_keys": true, "achievements": false, "inbox_enabled": true,
		"features": {"feeding": true, "moods": true, "petting": false, "break_reminders": "test_unlock:x"}}, true)
	_check(not store.allow_api_keys and not Features.in_build("feeding", store) and store.features["moods"] == "steam_dlc:7"
		and not Features.in_build("petting", store) and not store.achievements and store.inbox_enabled
		and store.features["break_reminders"] == true,
		"a file the player writes switches features off, but never on: not one the build leaves out, nor one waiting for an unlock")
	var real_user_file := BuddyConfig.user_file
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	BuddyConfig.user_file = SCRATCH.path_join("features_user.json")
	var extra := SCRATCH.path_join("features_extra.json")
	BuddyConfig.write_json(BuddyConfig.user_file, {"allow_api_keys": false, "features": {"moods": false, "feeding": "steam_dlc:1"}})
	BuddyConfig.write_json(extra, {"achievements": false, "features": {"petting": false}})
	var layered := BuddyConfig.load_all(extra)
	_check(not layered.allow_api_keys and not Features.in_build("moods", layered) and not Features.in_build("petting", layered)
		and not layered.achievements and layered.features["feeding"] == true and Features.in_build("break_reminders", layered),
		"the player's buddy_config.json and --config can leave features out, and cannot make one wait for an unlock")
	BuddyConfig.user_file = real_user_file
	BuddyConfig.load_all()  # (forgets the extra file again)
	Labels.set_overrides({})
	DirAccess.remove_absolute(SCRATCH.path_join("features_user.json"))
	DirAccess.remove_absolute(extra)

	# Unlocks: another switch for the build, from code.
	var locked := BuddyConfig.new()
	locked.apply({"features": {"feeding": "test_unlock:gold", "moods": "test_unlock:silver", "petting": "nobody:x"}})
	_check(not Features.in_build("feeding", locked), "a feature waiting for an unlocker there is none of is left out")
	Features.add_unlocker("test_unlock", func(value: String) -> bool: return value == "gold")
	_check(Features.in_build("feeding", locked) and not Features.in_build("moods", locked) and not Features.in_build("petting", locked),
		"an unlocker added from code says which are in the build")
	Features.remove_unlocker("test_unlock")
	_check(not Features.in_build("feeding", locked), "and once it is gone, they are left out again")
	_check(not Features.in_build("feeding", _locked_by_dlc()), "\"steam_dlc:...\" without Steam leaves the feature out")
	var older_rules := BuddyConfig.new()
	older_rules.apply({"allow_api_keys": "steam_dlc:5", "features": {"achievements": "steam_dlc:5", "inbox": "test_unlock:gold"}})
	Features.add_unlocker("test_unlock", func(_value: String) -> bool: return true)
	_check(not Features.in_build("api_keys", older_rules) and not Features.in_build("achievements", older_rules)
		and not Features.in_build("inbox", older_rules) and Features.in_build("dropped_files", older_rules),
		"an older switch cannot wait for an unlock: given a rule, it is left out rather than given away")
	Features.remove_unlocker("test_unlock")
	# Left out for good, asked where no unlocker may be (a buddy's pictures read on another thread):
	# a feature that waits for an unlock is not, and asking says nothing to the unlocker.
	var asked := [0]
	Features.add_unlocker("test_unlock", func(_value: String) -> bool:
		asked[0] += 1
		return false)
	_check(not Features.left_out("feeding", locked) and asked[0] == 0 and Features.left_out("feeding", no_treats)
		and not Features.left_out("feeding", plain) and Features.left_out("api_keys", older_rules)
		and not Features.left_out("dropped_files", older_rules) and Features.left_out("flying", plain),
		"a feature is left out for good only where the build says no, without asking any unlocker (asked %d times)" % asked[0])
	Features.remove_unlocker("test_unlock")

	# The help: parts for features the build leaves out are taken away.
	var text := "a\n@if feeding\nb\n@if moods\nc\n@end\n@end\n@if not feeding\nd\n@end\n@if feeding petting\ne\n@end\n@if flying\nf\n@end\ng"
	_check(Features.filter_help(text, plain) == "a\nb\nc\ne\ng", "the help keeps the parts for features the build has: %s" % [Features.filter_help(text, plain).split("\n")])
	_check(Features.filter_help(text, no_treats) == "a\nd\ne\ng", "and leaves out the rest: %s" % [Features.filter_help(text, no_treats).split("\n")])
	_check(Features.filter_help(text, _build_without(["feeding", "petting"])) == "a\nd\ng", "\"@if a b\" is shown when the build has either")

	# Each feature's own words: the help has them all, and a build that leaves out one feature (or
	# every one) has none of that one's. A new feature needs its words here too.
	var words_of := {
		"petting": ["Stroke it", "[b]Pet[/b]", "Petting", "petted", "a pat puts"],
		"feeding": ["a treat", "Treats", "crumbs", "iddle-click", "biscuit", "Cupcake", "full up", "arrot"],
		"moods": ["Moods", "dizzy", "full up"],
		"break_reminders": ["Remind me to take breaks", "Break reminders", "Remind me again"],
		"timers": ["Focus session", "Cancel the timer", "Ring again in", "--timer", "Power nap"],
		"hide_and_seek": ["[b]Play hide and seek[/b]", "Between 3 and 6 bushes"],
		"hide_and_seek_mates": ["Play hide and seek with...", "counts with its eyes shut"],
		"achievements": ["chievement"],
		"steam_workshop": ["Workshop"],
		"inbox": ["inbox folder", "import-inbox", "The inbox", "_failed"],
		"dropped_files": ["Drop pictures", "from a file", "drag a picture", "drag the .zip", "Drag it onto your buddy"],
		"api_keys": ["AI key"],
		"racing": ["Race the mates", "--race", "oval race track"],
		"fishing": ["Go fishing", "Stop fishing", "old boot", "--fish", "the coin of fishing"],
		"stick": ["Poke with a stick", "pokes in the ribs"],
		"bed": ["Go to bed", "patchwork quilt"],
		"trampoline": ["Bounce on the trampoline", "somersault"],
		"perching": ["Climb onto a window", "Perch on other windows", "Up on your windows", "title bar"],
		"hats": ["[b]Hat[/b]", "party hat", "[b]No hat[/b]", "--hat"],
		"colours": ["[b]Colour[/b]", "[b]Its own colours[/b]", "--colour"],
	}
	# (As on a computer whose other windows can be seen: without one, as here, the help leaves
	# perching out, as it is checked below.)
	var seen_before := DesktopInfo.fake
	DesktopInfo.fake = {"windows": []}
	var everything := _help_text()
	var original := BuddyConfig.current()
	var traces := PackedStringArray()
	for f in Features.all():
		if not words_of.has(f.id):
			traces.append("no words listed for " + f.id)
	for id: String in words_of.keys():
		BuddyConfig.use(_build_without([id]))
		var without := _help_text()
		for words: String in words_of[id]:
			if not everything.contains(words):
				traces.append("missing " + words)
			if without.contains(words):
				traces.append("without %s, left over: ...%s..." % [id, without.substr(maxi(0, without.find(words) - 50), 100)])
	BuddyConfig.use(_build_without(words_of.keys()))
	var bare := _help_text()
	BuddyConfig.use(original)
	for id: String in words_of.keys():
		for words: String in words_of[id]:
			if bare.contains(words):
				traces.append("left over with every feature out: " + words)
	for marker: String in ["@if", "@end"]:
		if everything.contains(marker) or bare.contains(marker):
			traces.append("%s left in: ...%s..." % [marker, everything.substr(maxi(0, everything.find(marker) - 40), 80)])
	_check(traces.is_empty(), "the help tells of every feature, and a build that leaves one out has no word of it: %s" % [traces])
	# And what is said of one feature is there whatever else a build leaves out (the row for --fish
	# was once inside hide and seek's).
	BuddyConfig.use(_build_without(["hide_and_seek", "hide_and_seek_mates"]))
	var no_seek := _help_text()
	BuddyConfig.use(original)
	_check(no_seek.contains("--fish") and no_seek.contains("Go fishing"), "a build without hide and seek still tells of fishing, and of --fish")
	_check(everything.contains("The bushes of hide and seek are cut out") and not no_seek.contains("The bushes of hide and seek"),
		"About tells where the bushes come from, in a build with hide and seek, as it tells of the pond, the boot and the coin")
	DesktopInfo.fake = seen_before

	# Achievements about a feature the build leaves out are neither shown nor given.
	var a := Achievements.load_all()
	a.persist = false
	var treat_ids := ["SNACK_TIME", "A_BIT_OF_EVERYTHING", "NOT_ANOTHER_BITE"]
	BuddyConfig.use(no_treats)
	var left_out := true
	for d in a.shown():
		left_out = left_out and not treat_ids.has(d.id)
	a.add("treats")
	a.add("full_ups")
	_check(left_out and not a.is_unlocked("SNACK_TIME") and not a.is_unlocked("NOT_ANOTHER_BITE") and _shown_on_a_desktop(a).size() == 32,
		"a build without treats shows no achievement for them, and gives none (%d shown)" % _shown_on_a_desktop(a).size())
	BuddyConfig.use(_build_without(["moods"]))
	a.add("full_ups")
	_check(not a.is_unlocked("NOT_ANOTHER_BITE"), "one about two features needs both")
	BuddyConfig.use(original)
	a.add("treats")
	_check(a.is_unlocked("SNACK_TIME"), "with treats, a treat gives Snack Time")
	var goals := {}
	for d in a.definitions:
		goals[d.id] = d
	var features_of := {"GENTLE_TOUCH": ["petting"], "WELL_LOVED": ["petting"], "SNACK_TIME": ["feeding"],
		"A_BIT_OF_EVERYTHING": ["feeding"], "NOT_ANOTHER_BITE": ["feeding", "moods"], "SEEING_STARS": ["moods"],
		"PEEKABOO": ["hide_and_seek"], "EAGLE_EYED": ["hide_and_seek"], "PLAYMATES": ["hide_and_seek_mates"],
		"SHARING_IS_CARING": ["steam_workshop"], "ADOPTED": ["steam_workshop"], "GONE_FISHING": ["fishing"],
		"OLD_BOOT": ["fishing"], "LUCKY_COIN": ["fishing"], "PATIENT_ANGLER": ["fishing"], "WINDOW_SEAT": ["perching"]}
	var wrong := PackedStringArray()
	for d in a.definitions:
		if d.features != PackedStringArray(features_of.get(d.id, [])):
			wrong.append("%s %s" % [d.id, d.features])
	_check(goals["A_BIT_OF_EVERYTHING"].goal == MateBrain.TREATS.size() and wrong.is_empty(),
		"A Bit of Everything asks for every treat, and each achievement about a feature names it: %s" % [wrong])
	var counts := []
	for off: String in ["petting", "moods"]:
		BuddyConfig.use(_build_without([off]))
		counts.append(_shown_on_a_desktop(a).size())
	BuddyConfig.use(original)
	_check(counts == [33, 33], "a build without petting, or without moods, shows two achievements fewer: %s" % [counts])
	# Where the other windows cannot be seen (a Mac, Wayland, a phone, the web, and here, without a
	# screen) no mate can perch: Window Seat is not shown, so the count can be completed, unless it
	# was had already (on another computer, through Steam); and the help says nothing of perching.
	var seat_shown := func() -> bool: return a.shown().any(func(d: Achievements.Definition) -> bool: return d.id == "WINDOW_SEAT")
	_check(not Features.works_here("perching") and not seat_shown.call() and _shown_on_a_desktop(a).size() == a.shown().size() + 1,
		"where no mate can perch, Window Seat is not shown (%d shown)" % a.shown().size())
	var no_windows := _help_text()
	var told_of := PackedStringArray()
	for words: String in ["Climb onto a window", "Perch on other windows", "Up on your windows", "title bar"]:
		if no_windows.contains(words):
			told_of.append(words)
	_check(told_of.is_empty() and not no_windows.contains("@if") and no_windows.contains("Bounce on the trampoline"),
		"nor does the help tell of perching there, though the build has it: %s" % [told_of])
	a.add("perches")
	_check(a.is_unlocked("WINDOW_SEAT") and seat_shown.call(), "one had already, through Steam, is shown")


## [method Achievements.shown] as on a computer whose other windows can be seen, where a mate can
## perch (without a screen, as here, none can, and Window Seat is left out).
func _shown_on_a_desktop(a: Achievements) -> Array[Achievements.Definition]:
	var was := DesktopInfo.fake
	DesktopInfo.fake = {"windows": []}
	var list := a.shown()
	DesktopInfo.fake = was
	return list


## Every help page, titles too, as the build in use has it.
func _help_text() -> String:
	var text := ""
	for page in HelpPages.pages():
		text += str(page["title"]) + "\n" + str(page["text"]) + "\n"
	return text


## A build whose treats wait for a Steam DLC.
func _locked_by_dlc() -> BuddyConfig:
	var config := BuddyConfig.new()
	config.apply({"features": {"feeding": "steam_dlc:1234"}})
	return config


func _test_toys() -> void:
	print("Toys: a carrot, a stick, a bed and a trampoline")
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var settings := _quiet_settings()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var mochi := library.load_character("mochi")
	var brain := _standing_brain(mochi, settings, clock, conductor, 800.0)
	var events: Array = []
	brain.happened.connect(func(what: String, detail: String) -> void: events.append([what, detail]))
	_run([brain], 0.5, now)

	# The carrot: a treat like the others.
	_check(brain.feed("carrot") and brain.eating() == "carrot" and events == [["treat", "carrot"]], "a carrot is a treat")
	var carrot: Particle = null
	for each in brain.particles.items:
		if each.kind == Particle.Kind.TREAT:
			carrot = each
	_check(carrot != null and carrot.variant == MateBrain.TREATS.find("carrot") and MateBrain.CRUMBS.size() == MateBrain.TREATS.size(),
		"it is drawn as a carrot, with crumbs of its own colour")
	var batch := ShapeBatch.new()
	MateRenderer._add_particle(batch, carrot, Vector2(100.0, 100.0), 150.0)
	_check(batch.shapes >= 6, "the carrot is drawn: its leaves, its root and its ridges (%d shapes)" % batch.shapes)
	_run([brain], MateBrain.EAT_SECONDS + 1.0, now)

	# The bed.
	events.clear()
	_check(brain.go_to_bed() and brain.in_bed() and brain.state == MateBrain.State.SLEEP and brain.toy == MateBrain.Toy.BED
		and events == [["bed", ""]] and is_equal_approx(brain.toy_x, brain.foot_x), "Go to bed puts a bed under the mate, and it gets in")
	var highest := 0.0
	for i in range(roundi(MateBrain.CLIMB_SECONDS * 60.0)):
		now[0] += 1.0 / 60.0
		brain.update(1.0 / 60.0)
		highest = maxf(highest, brain.body.y)
	_run([brain], 1.0, now)
	_check(highest > MateBrain.BED_LIFT + 0.1 and is_equal_approx(brain.toy_shown, 1.0) and absf(brain.body.y - MateBrain.BED_LIFT) < 0.01
		and brain.clip() == "sleep", "it hops in, the bed springs up, and it sleeps on the mattress (%.2f up)" % brain.body.y)
	_check(brain.in_bed() and not brain.toy_busy(), "asleep in bed, nothing moves: the app may rest")
	_run([brain], 30.0, now)
	_check(brain.in_bed(), "a sleep in bed is longer than a nap")
	brain.sleep()
	brain.pet()
	_check(brain.in_bed() and brain.state == MateBrain.State.SLEEP, "petted, or sent for a nap, it sleeps on in bed")
	events.clear()
	brain.poke()
	_run([brain], MateBrain.TOY_POP + 0.5, now)
	_check(brain.state == MateBrain.State.IDLE and events.has(["wake_up", ""]) and brain.toy == MateBrain.Toy.NONE
		and absf(brain.body.y) < 0.01, "a click wakes it: it hops out, and the bed folds away")
	brain.go_to_bed()
	_run([brain], 1.0, now)
	brain.begin_drag()
	brain.drag_to(brain.foot_x + 300.0, brain.foot_y - 200.0)
	_run([brain], MateBrain.TOY_POP + 0.1, now)
	brain.end_drag()
	_check(brain.toy == MateBrain.Toy.NONE, "picked up, it is out of bed, and the bed goes")
	_run([brain], 3.0, now)

	# The trampoline.
	events.clear()
	_check(brain.bounce() and brain.state == MateBrain.State.BOUNCE and brain.toy == MateBrain.Toy.TRAMPOLINE and events == [["bounce", ""]],
		"Bounce on the trampoline puts one under the mate, and it gets on")
	var top := 0.0
	var sagged := 0.0
	var flips := 0
	var spinning := false
	var t := 0.0
	var x := brain.foot_x
	while brain.state == MateBrain.State.BOUNCE and t < 30.0:
		now[0] += 1.0 / 60.0
		t += 1.0 / 60.0
		brain.update(1.0 / 60.0)
		top = maxf(top, brain.body.y)
		sagged = maxf(sagged, brain.toy_sag)
		if absf(brain.body.spin) > 1.0 and not spinning:
			flips += 1
		spinning = absf(brain.body.spin) > 1.0
	var landings: int = brain.get("_bounces_done")
	_check(t < 15.0 and landings >= MateBrain.BOUNCES.x and landings <= MateBrain.BOUNCES.y,
		"it bounces %d times, then hops off (%.1f seconds)" % [landings, t])
	_check(top > MateBrain.TRAMPOLINE_LIFT + 0.2 and top <= MateBrain.TRAMPOLINE_LIFT + MateBrain.BOUNCE_HEIGHT.y + 0.01
		and sagged > 0.4 and is_equal_approx(brain.foot_x, x), "high, but not out of its window (%.2f heights), the mat giving under it (%.2f), on the spot" % [top, sagged])
	_run([brain], MateBrain.TOY_POP + 0.1, now)
	_check(brain.state == MateBrain.State.IDLE and brain.toy == MateBrain.Toy.NONE and absf(brain.body.y) < 0.01,
		"then the trampoline folds away")
	# A poke while it bounces: the next bounce is the biggest, with a somersault.
	brain.bounce()
	while brain.get("_bounce_part") != 2:
		_run([brain], 1.0 / 60.0, now)
	brain.poke()
	while brain.get("_bounce_part") == 2:
		_run([brain], 1.0 / 60.0, now)
	while brain.get("_bounce_part") != 2:
		_run([brain], 1.0 / 60.0, now)
	var air: float = brain.get("_bounce_air")
	_check(brain.get("_flip") != 0 and is_equal_approx(air, 2.0 * sqrt(2.0 * MateBrain.BOUNCE_HEIGHT.y / MateBrain.BOUNCE_GRAVITY)),
		"a poke on the trampoline asks for the big bounce, with a somersault")
	_check(not brain.go_to_bed() or (brain.in_bed() and brain.toy == MateBrain.Toy.BED), "from the trampoline it can go straight to bed")
	brain.put_toys_away()
	_run([brain], 1.0, now)

	# The stick: three pokes from one side, each one a click's poke.
	events.clear()
	_check(brain.poke_with_stick(1) and not brain.poke_with_stick(-1) and brain.stick_side == 1 and events == [["stick", ""]],
		"a stick comes to poke it, one at a time")
	var reach_most := 0.0
	var leaned := 0.0
	for i in range(roundi(MateBrain.STICK_SECONDS * 60.0) + 10):
		now[0] += 1.0 / 60.0
		brain.update(1.0 / 60.0)
		reach_most = maxf(reach_most, MateBrain.stick_reach(brain.stick_t).x)
		leaned = minf(leaned, brain.body.lean)
	_check(events.count(["poke", ""]) == MateBrain.STICK_JABS.size() and brain.stick_t < 0.0 and reach_most > 1.3 and leaned < -3.0,
		"it pokes it %d times from its right, and it leans away; then the stick goes" % events.count(["poke", ""]))
	brain.sleep()
	events.clear()
	brain.poke_with_stick()
	_run([brain], 1.5, now)
	_check(events.has(["wake_up", ""]) and brain.state != MateBrain.State.SLEEP, "the stick wakes a sleeping mate")
	_run([brain], 2.0, now)

	# No toys while it is carried, in the air, hidden, fishing or in a game.
	brain.begin_drag()
	_check(not brain.go_to_bed() and not brain.bounce() and not brain.poke_with_stick() and brain.toy == MateBrain.Toy.NONE,
		"no toys while it is carried")
	brain.end_drag()
	_run([brain], 2.0, now)
	brain.playing = true
	_check(not brain.go_to_bed() and not brain.bounce() and brain.poke_with_stick(), "nor a bed or a trampoline in a game (a stick, yes)")
	brain.playing = false
	_run([brain], 3.0, now)

	# Drawing: each toy, behind the mate and in front of it; nothing with none.
	var drawn := {}
	for kind: String in ["bed", "trampoline"]:
		if kind == "bed":
			brain.go_to_bed()
		else:
			brain.bounce()
		_run([brain], 0.5, now)
		var behind := ShapeBatch.new()
		var front := ShapeBatch.new()
		ToyArt.add_behind(behind, brain, Vector2(150.0, 280.0), 150.0)
		ToyArt.add_in_front(front, brain, Vector2(150.0, 280.0), 150.0)
		drawn[kind] = [behind.shapes, front.shapes]
		brain.put_toys_away()
		_run([brain], 1.0, now)
	var none := ShapeBatch.new()
	ToyArt.add_behind(none, brain, Vector2(150.0, 280.0), 150.0)
	ToyArt.add_in_front(none, brain, Vector2(150.0, 280.0), 150.0)
	brain.poke_with_stick()
	_run([brain], 1.0, now)
	var stick := ShapeBatch.new()
	ToyArt.add_stick(stick, brain, Vector2(150.0, 280.0), 150.0, 40.0)
	_check(drawn["bed"][0] > 5 and drawn["bed"][1] > 5 and drawn["trampoline"][0] > 5 and drawn["trampoline"][1] > 3
		and none.shapes == 0 and stick.shapes >= 4, "each toy is drawn behind the mate and in front of it, and the stick too: %s" % [drawn])
	# All there, a toy is drawn from copies of its parts kept for the mate's height (ToyArt._kept),
	# moved to where it stands: exactly the shapes worked out afresh, with something between its
	# two layers (a buddy drawn in code) or not. The trampoline's mat is made afresh each frame.
	var differ := PackedStringArray()
	_run([brain], 3.0, now)  # (the stick above gone first: a poke would wake it out of bed)
	for kind: String in ["bed", "trampoline"]:
		if kind == "bed":
			brain.go_to_bed()
		else:
			brain.bounce()
		_run([brain], 0.5, now)
		if not brain.toy_out() or brain.toy_shown < 1.0:
			differ.append("the %s is not all there (%.2f shown)" % [kind, brain.toy_shown])
		for h: float in [150.0, 97.5]:
			for at: Vector2 in [Vector2(150.0, 280.0), Vector2(31.0, 412.5)]:
				for between: bool in [false, true]:
					var kept := ShapeBatch.new()
					var fresh := ShapeBatch.new()
					var xform := Transform2D(0.0, Vector2.ONE, 0.0, at)
					ToyArt.add_behind(kept, brain, at, h)
					if kind == "bed":
						ToyArt._bed_back(fresh, h, xform, 1.0)
					else:
						ToyArt._trampoline_frame_back(fresh, h, xform, 1.0)
						ToyArt._trampoline_mat(fresh, h, xform, 1.0, brain.toy_sag)
					if between:
						for each: ShapeBatch in [kept, fresh]:
							each.add_fill(Painter.ellipse_pixels(at - Vector2(0.0, h * 0.5), 0.2 * h, 0.3 * h), Color.ORANGE)
					ToyArt.add_in_front(kept, brain, at, h)
					# (And drawn from the kept parts, not afresh: else the two would match anyway.)
					var slots: Variant = ToyArt._kept_layers.get(h)
					var back_layer: int = ToyArt.Layer.BED_BACK if kind == "bed" else ToyArt.Layer.TRAMPOLINE_BACK
					var front_layer: int = ToyArt.Layer.BED_FRONT if kind == "bed" else ToyArt.Layer.TRAMPOLINE_FRONT
					if slots == null or (slots as Array)[back_layer] == null or (slots as Array)[front_layer] == null:
						differ.append("the %s, %d tall, was not drawn from kept parts" % [kind, h])
					if kind == "bed":
						ToyArt._bed_front(fresh, h, xform, 1.0)
					else:
						ToyArt._trampoline_front(fresh, h, xform, 1.0)
					if kept.vertices != fresh.vertices or kept.colors != fresh.colors or kept.indices != fresh.indices \
							or kept.shapes != fresh.shapes:
						differ.append("%s at %s, %d tall%s" % [kind, at, h, " (with a shape between)" if between else ""])
		brain.put_toys_away()
		_run([brain], 1.0, now)
	# More heights than are kept: the one kept longest goes first, and only that one.
	var first := 1000.5  # (heights nothing else draws at)
	for i in range(ToyArt.KEPT_HEIGHTS + 3):
		ToyArt._kept(ToyArt.Layer.BED_BACK, first + i)
	var kept_all := true
	for i in range(3, ToyArt.KEPT_HEIGHTS + 3):
		kept_all = kept_all and ToyArt._kept_layers.has(first + i)
	_check(differ.is_empty() and ToyArt._kept_layers.size() == ToyArt.KEPT_HEIGHTS and kept_all
		and not ToyArt._kept_layers.has(first + 2.0),
		"a toy that is all there is drawn from parts kept for the mate's height, exactly as if worked out afresh, and they are kept for %d heights at most, the oldest let go of first: %s" % [ToyArt.KEPT_HEIGHTS, differ])
	# They fit in the mate's window (MateStage: at least 1.7 heights wide, 1.95 tall, feet 0.14 up).
	_check(MateBrain.BED_WIDTH / 2.0 + 0.08 <= 0.85 and MateBrain.TRAMPOLINE_WIDTH / 2.0 + 0.04 <= 0.85
		and MateBrain.TRAMPOLINE_LIFT + MateBrain.BOUNCE_HEIGHT.y + 0.14 + 1.0 <= 1.95 - 0.14,
		"the bed and the trampoline fit in the mate's window, and so do the bounces with a click's hop on top")

	# Other mates keep off a mate's toy, and the toy stays where it is.
	_run([brain], MateBrain.STICK_SECONDS, now)  # (the stick gone first: it would wake it)
	var other := _standing_brain(library.load_character("kori"), settings, clock, conductor, brain.foot_x + 60.0)
	brain.go_to_bed()
	var bed_x := brain.foot_x
	var mates: Array[MateBrain] = [brain, other]
	for i in range(240):
		now[0] += 1.0 / 60.0
		brain.update(1.0 / 60.0)
		other.update(1.0 / 60.0)
		MateCrowd.step(mates, 1.0 / 60.0)
	_check(is_equal_approx(brain.foot_x, bed_x) and brain.in_bed()
		and absf(other.foot_x - bed_x) >= MateCrowd.half_width(brain) + MateCrowd.half_width(other) - 2.0,
		"a mate beside the bed is eased off it, and the one in bed stays put (%.0f apart)" % absf(other.foot_x - bed_x))
	library.close_all()


func _test_hats_and_colours() -> void:
	print("Hats and colours")
	# ---- The hats, drawn in code ---------------------------------------------------------------
	var counts := {}
	var unlabelled := PackedStringArray()
	for hat: String in HatArt.HATS:
		var batch := ShapeBatch.new()
		HatArt.add(batch, hat, 60.0, Transform2D(0.0, Vector2(100.0, 100.0)))
		counts[hat] = batch.shapes
		if not Labels.DEFAULTS.has("hat." + hat) or HatArt.height_of(hat) <= 0.0 or HatArt.reach_of(hat, 0.4) <= 0.0:
			unlabelled.append(hat)
	var none := ShapeBatch.new()
	HatArt.add(none, "", 60.0, Transform2D.IDENTITY)
	HatArt.add(none, "fedora", 60.0, Transform2D.IDENTITY)
	HatArt.add_kept(none, "", 60.0, Transform2D.IDENTITY, HatArt.Kept.new())
	HatArt.add_kept(none, "fedora", 60.0, Transform2D.IDENTITY, HatArt.Kept.new())
	var shapely := counts.values().all(func(n: int) -> bool: return n > 3 and n <= 20)
	_check(shapely and none.shapes == 0 and unlabelled.is_empty() and Labels.DEFAULTS.has("hat.none") and HatArt.is_known("")
		and not HatArt.is_known("fedora") and HatArt.reach_of("", 0.4) == 0.0,
		"every hat is a handful of shapes (at most 20: %s), with a name and a height; no hat, or one it does not know, is none" % [counts])
	# How tall a hat is comes from its shapes: on a head, at every size, it reaches as far above the
	# head as the room kept for it, to the pixel (its smooth rim).
	var heights := PackedStringArray()
	for hat: String in HatArt.HATS:
		for width: float in [30.0, 45.0, 60.0, 90.0, 150.0, 300.0]:
			var on_head := ShapeBatch.new()
			HatArt.add(on_head, hat, width, HatArt.place(Vector4(0.0, -0.9, width / 150.0, 0.0), 150.0))
			var top := 0.0
			for corner in on_head.vertices:
				top = minf(top, corner.y)
			var above := -0.9 * 150.0 - top
			if absf(above - HatArt.reach_of(hat, width)) > ShapeBatch.FEATHER:
				heights.append("%s %.0f wide: %.1f pixels above the head, %.1f kept" % [hat, width, above, HatArt.reach_of(hat, width)])
	_check(heights.is_empty(), "every hat, at every size, reaches as far above the head as the room kept for it: %s" % [heights])
	# A hat is worked out once for a width and kept; the copy is exactly the shapes worked out afresh,
	# moved, with or without shapes before it in the batch. It is worked out again only for another
	# hat, or another width.
	var differ := PackedStringArray()
	var keeper := HatArt.Kept.new()
	var worked := HatArt.worked_out
	for hat: String in ["flowers", "santa"]:
		for width: float in [61.3, 33.0]:
			for between: bool in [false, true]:
				var xform := Transform2D(0.4, Vector2(1.2, 0.9), 0.1, Vector2(140.0, 77.0))
				var kept := ShapeBatch.new()
				var fresh := ShapeBatch.new()
				if between:
					for each: ShapeBatch in [kept, fresh]:
						each.add_fill(Painter.ellipse_pixels(Vector2(20.0, 30.0), 10.0, 6.0), Color.ORANGE)
				HatArt.add_kept(kept, hat, width, xform, keeper)
				HatArt.add(fresh, hat, roundf(width), xform)
				var close := kept.vertices.size() == fresh.vertices.size()
				for i in range(mini(kept.vertices.size(), fresh.vertices.size())):
					close = close and kept.vertices[i].is_equal_approx(fresh.vertices[i])
				if not close or kept.colors != fresh.colors or kept.indices != fresh.indices or kept.shapes != fresh.shapes:
					differ.append("%s %.1f%s" % [hat, width, " (after a shape)" if between else ""])
	worked = HatArt.worked_out - worked
	_check(differ.is_empty() and worked == 4 and counts["flowers"] <= 15,
		"a hat is drawn from a copy kept for its width (the flower crown is %d shapes), exactly as if worked out afresh, and worked out again only for another hat or width (%d times for 4): %s"
			% [counts["flowers"], worked, differ])
	# Its back is at the back of the head: a hat is mirrored for pictures that face left.
	var spot := Vector4(0.02, -0.9, 0.4, 5.0)
	var right := HatArt.place(spot, 100.0, 1)
	var left := HatArt.place(spot, 100.0, -1)
	_check(right.origin.is_equal_approx(left.origin) and right.x.is_equal_approx(-left.x) and right.y.is_equal_approx(left.y)
		and right.origin.is_equal_approx(Vector2(2.0, -90.0) + Vector2(0.0, HatArt.SINK * 40.0).rotated(deg_to_rad(5.0))),
		"a hat sits on its spot, tilted as it is and a little sunk into the head, its back (a Santa hat's flop) behind the head whichever way the picture faces")
	var narrowed := HatArt.place(spot, 100.0, 1, 0.25)
	_check(narrowed.origin.is_equal_approx(right.origin) and narrowed.x.is_equal_approx(right.x * 0.25) and narrowed.y.is_equal_approx(right.y),
		"a hat turned round with its buddy is narrower, not shorter")
	# A head that moved on while nothing was found in the frames between is followed, not held where
	# it was (a hundred pixels a height: it may go twelve a frame).
	var lost := Vector3(NAN, NAN, NAN)
	var moved := HatSpots.steady(PackedVector3Array([Vector3(50, 20, 30), Vector3(50, 20, 30), lost, lost, lost, lost,
		Vector3(80, 20, 30), Vector3(80, 20, 30), Vector3(80, 20, 30), Vector3(80, 20, 30)]), 100.0, Vector2(50, 120), Vector2(NAN, NAN))
	_check(is_equal_approx(moved[3].x, 80.0) and is_equal_approx(moved[4].x, 80.0) and not moved[1].is_finite(),
		"a head that moved on in frames where nothing was found is followed: %s" % [moved])
	# A head that drops further than that in one frame (a dive) is followed at once; something that
	# appears higher up (a moon behind it) is not, for a while.
	var high := Vector3(50, 20, 30)
	var low := Vector3(52, 60, 30)
	var dived := HatSpots.steady(PackedVector3Array([high, high, high, high, low, low, low, low, low, low, low, low]), 100.0,
		Vector2(50, 120), Vector2(NAN, NAN))
	var mooned := HatSpots.steady(PackedVector3Array([low, low, low, low, high, high, high, high, low, low, low, low]), 100.0,
		Vector2(50, 120), Vector2(NAN, NAN))
	_check(dived[2].is_equal_approx(low) and dived[3].is_equal_approx(low) and mooned[2].is_equal_approx(low),
		"a head that drops further than a step at once is followed down, and the hat does not jump up to what appears above it: %s %s" % [dived, mooned])

	# ---- The colour variants -----------------------------------------------------------------
	var library := CharacterLibrary.new()
	library.scan()
	var kori := library.load_character("kori")
	var remix := library.load_character("remix")
	var hana := library.load_character("hana")
	var no_labels := PackedStringArray()
	for variant: String in ColourVariants.VARIANTS:
		if not Labels.DEFAULTS.has("colour." + variant):
			no_labels.append(variant)
	var red := Color(0.85, 0.15, 0.2, 0.7)
	_check(no_labels.is_empty() and Labels.DEFAULTS.has("colour.own") and ColourVariants.is_known("") and not ColourVariants.is_known("teal")
		and ColourVariants.look("", kori) == null and ColourVariants.look("teal", kori) == null and ColourVariants.apply(red, "", kori) == red,
		"every colour variant has a name; its own colours, or one it does not know, change nothing")
	var wrong := PackedStringArray()
	for variant: String in ColourVariants.VARIANTS:
		var look := ColourVariants.look(variant, kori)
		for colour: Color in [Color.BLACK, Color.WHITE]:
			var shown := look.apply(colour)
			if Vector3(shown.r - colour.r, shown.g - colour.g, shown.b - colour.b).length() > 0.12 and variant != "midnight" and variant != "snow":
				wrong.append("%s turns %s into %s" % [variant, colour.to_html(false), shown.to_html(false)])
		for colour: Color in [red, Color(0.2, 0.9, 0.3, 0.25), Color(0.5, 0.5, 0.5), kori.main_colour]:
			var shown := look.apply(colour)
			if not is_equal_approx(shown.a, colour.a) or shown.r < 0.0 or shown.g > 1.0 or shown.b > 1.0 or shown.r > 1.0:
				wrong.append("%s spoils %s: %s" % [variant, colour, shown])
		# The colour the buddy mostly is takes the variant's hue.
		var own := ColourVariants.to_yiq(Vector3(kori.main_colour.r, kori.main_colour.g, kori.main_colour.b))
		var shown := look.apply(kori.main_colour)
		var turned := ColourVariants.to_yiq(Vector3(shown.r, shown.g, shown.b))
		var target := deg_to_rad(float(ColourVariants.PARAMETERS[variant][0]))
		if variant != "snow" and absf(angle_difference(atan2(turned.z, turned.y), target)) > deg_to_rad(12.0):
			wrong.append("%s gives Kori's own colour (hue %.0f) the hue %.0f, not %.0f" % [variant, rad_to_deg(atan2(own.z, own.y)),
				rad_to_deg(atan2(turned.z, turned.y)), rad_to_deg(target)])
	_check(wrong.is_empty(), "each variant turns the buddy's own colour to its hue, keeps black outlines, white highlights and see-through parts, and stays in range: %s" % [wrong])
	# A person keeps their skin; the rest of them changes.
	var skin_kept := hana.skin.size() >= 1
	for variant: String in ColourVariants.VARIANTS:
		var look := ColourVariants.look(variant, hana)
		for colour in hana.skin:
			skin_kept = skin_kept and look.apply(colour).is_equal_approx(colour)
		skin_kept = skin_kept and not look.apply(Color(0.15, 0.35, 0.4)).is_equal_approx(Color(0.15, 0.35, 0.4))
	_check(skin_kept, "a person's skin (Hana's) is the same in every variant, and her clothes are not")
	# The colour a picture is mostly: the commonest hue, apart from greys and skin.
	var image := Image.create(60, 60, false, Image.FORMAT_RGBA8)
	image.fill_rect(Rect2i(0, 0, 60, 40), Color("#3fa040"))  # green, most of it
	image.fill_rect(Rect2i(0, 40, 60, 12), Color("#d02020"))  # red, less of it
	image.fill_rect(Rect2i(0, 52, 60, 8), Color("#808080"))  # grey
	var greens := ColourVariants.main_colour_of(image, PackedColorArray())
	var reds := ColourVariants.main_colour_of(image, PackedColorArray([Color("#3fa040")]))
	var grey := Image.create(20, 20, false, Image.FORMAT_RGBA8)
	grey.fill(Color(0.4, 0.4, 0.4))
	_check(greens.g > greens.r and greens.g > greens.b and reds.r > reds.g and ColourVariants.main_colour_of(grey, PackedColorArray()).a == 0.0
		and kori.main_colour.b > kori.main_colour.r and remix.main_colour.a > 0.0,
		"a buddy's own colour is the commonest one in its idle picture (green), apart from its skin (then red); a grey one has none")
	var made := ColourVariants.look("mint", kori).material()
	var skinned := ColourVariants.look("mint", hana).material()
	_check(made == ColourVariants.look("mint", kori).material() and made.shader == ColourVariants.shader(false)
		and made.get_shader_parameter("curve") == ColourVariants.look("mint", kori).curve and made.get_shader_parameter("skin") == null
		and skinned.shader == ColourVariants.shader(true) and not made.shader.code.contains("skin")
		and (skinned.get_shader_parameter("skin") as PackedVector3Array).size() == ColourVariants.MOST_SKIN_COLOURS,
		"a look is made once, with its material and the shader's settings; only a character with skin has the shader's sums for it")
	# Both shaders compile. (One that does not lists none of its settings, and Godot only says so in
	# its log and carries on without it: the material keeps its parameters all the same.)
	var plain_settings := ColourVariants.shader(false).get_shader_uniform_list().size()
	var skin_settings := ColourVariants.shader(true).get_shader_uniform_list().size()
	_check(plain_settings == 3 and skin_settings == 4,
		"the colour variants' shaders compile: %d settings, and %d with the skin's" % [plain_settings, skin_settings])

	# ---- Where a hat sits on a picture buddy -------------------------------------------------
	# A made-up buddy 120 by 160 pixels a frame: a round head on a body, with two thin ears, its head
	# bobbing a little; in two frames a ball in the air over its head. And a dance in which its head
	# flies up off its body and back (a little further each frame, as Frankie's does), and one in
	# which it spins round like a coin (narrower in frames 1 to 3, edge on in frame 2).
	var dir := SCRATCH.path_join("hat_pack")
	DirAccess.make_dir_recursive_absolute(dir)
	var bobs := [0, 2, 4, 6, 4, 2]
	var lifts := [0, 8, 16, 24, 16, 8]
	var sheet := Image.create(720, 160, false, Image.FORMAT_RGBA8)
	var tossed := Image.create(720, 160, false, Image.FORMAT_RGBA8)
	for k in range(6):
		for each: Image in [sheet, tossed]:
			var x0 := k * 120
			var up: int = lifts[k] if each == tossed else bobs[k]
			each.fill_rect(Rect2i(x0 + 35, 80, 50, 75), Color("#5a8ad0"))
			for y in range(160):
				for x in range(120):
					var head := Vector2(x - 60, y - 60 + up).length() <= 28.0
					var ear := (absi(x - 41) <= 3 or absi(x - 79) <= 3) and y >= 12 - up and y <= 40 - up
					var floating := each == sheet and (k == 1 or k == 2) and Vector2(x - 60, y - 8).length() <= 3.6
					if head or ear or floating:
						each.set_pixel(x0 + x, y, Color("#5a8ad0"))
	var widths := [1.0, 0.6, 0.15, 0.6, 1.0, 1.0]
	var spun := Image.create(720, 160, false, Image.FORMAT_RGBA8)
	for k in range(6):
		for y in range(160):
			for x in range(120):
				var u: float = (x - 60) / float(widths[k]) + 60.0
				var body := u >= 35.0 and u < 85.0 and y >= 80 and y < 155
				var head := Vector2(u - 60.0, y - 60).length() <= 28.0
				var ear := (absf(u - 41.0) <= 3.0 or absf(u - 79.0) <= 3.0) and y >= 12 and y <= 40
				if body or head or ear:
					spun.set_pixel(k * 120 + x, y, Color("#5a8ad0"))
	sheet.save_png(dir.path_join("idle_6x1.png"))
	tossed.save_png(dir.path_join("dance_toss_6x1.png"))
	spun.save_png(dir.path_join("dance_spin_6x1.png"))
	for clip: String in ["walk", "sit", "dance_held", "dance_hidden"]:
		sheet.save_png(dir.path_join(clip + "_6x1.png"))
	var json := FileAccess.open(dir.path_join("character.json"), FileAccess.WRITE)
	json.store_string(JSON.stringify({"name": "Hatty", "facing": "left", "skin": ["#ffd2b4", "nonsense"], "mainColour": "#336699",
		"hats": {"walk": false, "sit": [0.1, 0.9, 0.3], "dance_held": {"hold": [[1, 2]], "shift": [0.05, 0.02]},
			"dance_hidden": {"hide": [0, 0]}, "dance_spin": {"turn": [[1, 3]]}, "nap": "nonsense"}}))
	json.close()
	var loaded: Variant = SpritePackLoader.load_pack("hatty", dir)
	_check(loaded is SpriteCharacter, "a made-up buddy with hats in its character.json loads")
	if loaded is SpriteCharacter:
		var hatty: SpriteCharacter = loaded
		hatty.load_now(true)
		var idle := hatty.get_clip("idle").frames(true)
		var places := PackedStringArray()
		var on_head := idle.hats.size() == 6
		for i in range(idle.hats.size()):
			var at := idle.hats[i]
			places.append("(%.0f, %.0f, %.0f)" % [at.x - idle.anchor_x, at.y - idle.anchor_y, at.z])
			# The head's top is 123 pixels above the feet (and its bob), in the middle; it is about 41
			# pixels across a little below that.
			on_head = on_head and absf(at.x - idle.anchor_x) <= 3.0 and absf(at.y - idle.anchor_y + 123.0 + bobs[i]) <= 3.0 \
					and absf(at.z - 41.0) <= 8.0
		_check(on_head, "the hat sits on the top of the head, between the ears, and not on the ball in the air: %s" % [places])
		var toss := hatty.get_clip("dance_toss").frames(true)
		var followed := toss.hats.size() == 6
		places.clear()
		for i in range(toss.hats.size()):
			places.append("%.0f" % (toss.hats[i].y - toss.anchor_y))
			followed = followed and absf(toss.hats[i].y - toss.anchor_y + 123.0 + lifts[i]) <= 3.0
		_check(followed, "a head that flies off keeps its hat, frame by frame: %s" % [places])
		var frame := CharacterFrame.new()
		frame.clip = "walk"
		var walk := hatty.hat_spot(frame)
		frame.clip = "sit"
		var sit := hatty.hat_spot(frame)
		frame.clip = "idle"
		var idle_spot := hatty.hat_spot(frame)
		frame.clip = "dance_held"
		var held := PackedVector4Array()
		for i in range(6):
			frame.clip_time = i * 0.1 + 0.05
			held.append(hatty.hat_spot(frame))
		frame.clip = "dance_hidden"
		frame.clip_time = 0.05
		var hidden := hatty.hat_spot(frame)
		frame.clip_time = 0.15
		var shown := hatty.hat_spot(frame)
		# (Facing left: forward is to the left, -x; a shift up is a smaller y.)
		_check(not walk.is_finite() and sit.is_equal_approx(Vector4(-0.1, -0.9, 0.3, 0.0)) and idle_spot.is_finite()
			and is_equal_approx(idle_spot.z, hatty.hat_width) and hatty.hat_width > 0.2 and hatty.hat_width < 0.35,
			"character.json can say there is no hat in a clip (walk), or where it is (sit, facing left); elsewhere it is where the picture says, as wide as the head: %s %s %.2f" % [sit, idle_spot, hatty.hat_width])
		_check(held[1].is_equal_approx(held[0]) and held[2].is_equal_approx(held[0]) and not held[3].is_equal_approx(held[0])
			and absf(held[0].x - idle_spot.x + 0.05) < 0.01 and absf(held[0].y - idle_spot.y + 0.02) < 0.01
			and not hidden.is_finite() and shown.is_finite(),
			"and hold the hat where it was for some frames, move it, or leave it off for some: %s, %s" % [held, hidden])
		frame.clip = "dance_spin"
		var turns := PackedFloat32Array()
		var spun_at := PackedVector4Array()
		for i in range(6):
			frame.clip_time = i * 0.1 + 0.05
			turns.append(hatty.hat_turn(frame))
			spun_at.append(hatty.hat_spot(frame))
		var turning: Variant = hatty.hats.get("dance_spin")
		var straight := true
		for i in range(1, 4):
			straight = straight and spun_at[i].is_finite() and Vector2(spun_at[i].x - spun_at[0].x, spun_at[i].y - spun_at[0].y).length() < 0.02
		_check(turning is HatSpots.Rule and str((turning as HatSpots.Rule).turn) == str([Vector2i(1, 3)]) and turns[0] == 1.0 and turns[4] == 1.0
			and turns[5] == 1.0 and turns[2] <= 0.3 and turns[1] > 0.45 and turns[1] < 0.8 and turns[3] > 0.45 and turns[3] < 0.8,
			"in frames where a buddy spins round like a coin (turn in character.json), its hat narrows with it: %s" % [turns])
		frame.clip = "idle"
		_check(straight and hatty.hat_turn(frame) == 1.0,
			"...and goes straight on where the head is hard to find, seen edge on; elsewhere it is as wide as ever: %s" % [spun_at])
		_check(hatty.skin == PackedColorArray([Color("#ffd2b4")]) and hatty.main_colour.is_equal_approx(Color("#336699"))
			and hatty.hats.size() == 5, "character.json gives the skin colours and the main colour; what is not a colour or a hat place is left out")
		var report := PackChecker.report_for_folder(dir)
		_check(report.contains("idle") and report.contains("hat at (") and report.contains(", no hat"),
			"--check-character says where the hat usually is in each animation, or that it has none")
		hatty.close()
	# A build without hats does not look for where one would sit as it loads a buddy's pictures: its
	# clips, read then and later, have no places for one, and --check-character says nothing of hats.
	var with_hats := BuddyConfig.current()
	BuddyConfig.use(_build_without(["hats"]))
	var unhatted: Variant = SpritePackLoader.load_pack("hatty", dir)
	var placeless := unhatted is SpriteCharacter
	if unhatted is SpriteCharacter:
		var hatless := unhatted as SpriteCharacter
		placeless = hatless.get_clip("idle").frames(true).hats.is_empty() and hatless.get_clip("dance_toss").frames(true).hats.is_empty() \
				and not hatless.hat_spot(CharacterFrame.new()).is_finite()
		hatless.close()
	var hatless_report := PackChecker.report_for_folder(dir)
	BuddyConfig.use(with_hats)
	_check(placeless and hatless_report.contains("idle") and not hatless_report.contains("hat at (")
		and not hatless_report.contains(", no hat"),
		"a build without hats does not look for where one would sit as it reads a buddy's pictures, and its --check-character says nothing of hats")
	# Buddy Studio writes that report on another thread, where no unlocker may be asked (Steam's,
	# say). In a build whose hats wait for an unlock, the hat's places were looked for, and the report
	# says where they are without asking.
	var asked_elsewhere := [0]
	Features.add_unlocker("test_unlock", func(_value: String) -> bool:
		if OS.get_thread_caller_id() != OS.get_main_thread_id():
			asked_elsewhere[0] += 1
		return false)
	var locked_hats := BuddyConfig.new()
	locked_hats.characters_search = PackedStringArray(["res://characters"])
	locked_hats.apply({"features": {"hats": "test_unlock:hats"}})
	BuddyConfig.use(locked_hats)
	var studio_report := [""]
	var reporting := BackgroundWork.post(func() -> void: studio_report[0] = PackChecker.report_for_folder(dir), "a report in the background")
	WorkerThreadPool.wait_for_task_completion(reporting)
	BuddyConfig.use(with_hats)
	Features.remove_unlocker("test_unlock")
	_check(asked_elsewhere[0] == 0 and str(studio_report[0]).contains("hat at ("),
		"Buddy Studio's report, written on another thread, says where the hat sits in a build whose hats wait for an unlock, without asking the unlocker there (asked %d times)"
			% asked_elsewhere[0])
	for file in ["idle_6x1.png", "dance_toss_6x1.png", "walk_6x1.png", "sit_6x1.png", "dance_held_6x1.png", "dance_hidden_6x1.png",
			"dance_spin_6x1.png", "character.json"]:
		DirAccess.remove_absolute(dir.path_join(file))
	DirAccess.remove_absolute(dir)
	# The animation editor keeps all of it when it saves.
	var rest: Dictionary = load("res://tools/animation_editor.gd").call("_rest_of", {"name": "x", "clips": {}, "hats": {"walk": false},
		"hatWidth": 0.3, "hatUnder": 0.2, "skin": ["#ffffff"], "mainColour": "#123456"})
	_check(rest.has("hats") and rest.has("hatWidth") and rest.has("hatUnder") and rest.has("skin") and rest.has("mainColour"),
		"the animation editor keeps what character.json says about hats and colours")

	# Every buddy that comes with the app wears its hat on its head in every idle frame. (It moves
	# with the head, a fifth of a height at most from one frame to the next: Pebble squashes down
	# that far before a hop.)
	var astray := PackedStringArray()
	for info in library.available():
		var c := library.load_character(info.id)
		if not c is SpriteCharacter:
			continue
		var clip := (c as SpriteCharacter).get_clip("idle").frames(true)
		var frame := CharacterFrame.new()
		var last := Vector4(NAN, NAN, NAN, NAN)
		for i in range(clip.frame_count()):
			frame.clip_time = ((clip.ends[i - 1] if i > 0 else 0.0) + clip.ends[i]) * 0.5
			var at := c.hat_spot(frame)
			if not at.is_finite() or absf(at.x) > 0.3 * c.aspect_ratio or at.y < -1.05 or at.y > -0.55 \
					or (last.is_finite() and Vector2(at.x - last.x, at.y - last.y).length() > 0.2):
				astray.append("%s %d: %s" % [info.id, i, at])
				break
			last = at
		if c.hat_width < 0.15 or c.hat_width > 0.8:
			astray.append("%s is %.2f wide" % [info.id, c.hat_width])
	_check(astray.is_empty(), "every buddy's hat is on its head in every idle frame, near the middle and the top, never jumping, and as wide as a head: %s" % [astray])

	# Remix's hat follows his head: down as he crouches, round his neck as his head tilts.
	var frame := CharacterFrame.new()
	var upright := remix.hat_spot(frame)
	frame.limbs.crouch = 1.0
	var crouched := remix.hat_spot(frame)
	frame.limbs = LimbPose.rest()
	frame.limbs.head_tilt = 20.0
	var tilted := remix.hat_spot(frame)
	_check(upright.is_finite() and is_equal_approx(crouched.y - upright.y, 0.15) and tilted.x > 0.05 and tilted.y > upright.y
		and is_equal_approx(tilted.w, 20.0) and is_equal_approx(upright.z, remix.hat_width),
		"Remix's hat sits on his headphones, lower as he crouches, and goes round with his head as it tilts: %s %s %s" % [upright, crouched, tilted])

	# ---- Drawing -----------------------------------------------------------------------------
	var clock := BeatClock.new()
	var settings := _quiet_settings()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var conductor := Conductor.new(clock)
	var brain := _standing_brain(remix, settings, clock, conductor, 800.0)
	var view := MateView.new()
	view.brain = brain
	view.use_character(remix)
	view.character_height = 150.0
	view.origin = Vector2(672.0, 615.0)
	_run([brain], 0.5, now)
	var bare := view.picture()
	view.set_look("party", "")
	var hatted := view.picture()
	view.set_look("party", "")
	_check(bare.key.size() == hatted.key.size() and bare.looks_different(hatted) and not hatted.looks_different(view.picture()),
		"a hat put on is drawn straight away, and the same look again is the same picture")
	brain.poke()
	_run([brain], 0.1, now)
	var before := ShapeBatch.sent
	view._draw()
	var sent := ShapeBatch.sent - before
	var party := ShapeBatch.new()
	HatArt.add(party, "party", 1.0, Transform2D.IDENTITY)
	_check(sent == 1 and not brain.particles.items.is_empty(), "Remix, his shadow, his hat and the hearts are still drawn in one piece (%d)" % sent)
	# The same in a colour: as many shapes, with as many corners, in other colours; the hat's and the
	# shadow's are their own.
	var counted := CountingBatch.new()
	(remix as DrawnCharacter).add_shapes(counted, view, Transform2D.IDENTITY, 150.0, view.current_frame())
	view.set_look("party", "rose")
	var rosy := CountingBatch.new()
	(remix as DrawnCharacter).add_shapes(rosy, view, Transform2D.IDENTITY, 150.0, view.current_frame())
	_check(rosy.asked == counted.asked and rosy.corners == counted.corners and rosy.colors != counted.colors
		and not view.has_layers(), "Remix in rose is painted with as many shapes and corners, in other colours, and needs no layers of his own")
	var hat_colours := ShapeBatch.new()
	HatArt.add_kept(hat_colours, "party", roundf(remix.hat_width * 150.0), Transform2D.IDENTITY, HatArt.Kept.new())
	view._shapes.clear()
	view.call("_add_hat", 150.0, view.feet_in_window(), view.current_frame())
	_check(view._shapes.colors == hat_colours.colors, "and his hat keeps its own colours")
	view._shapes.clear()
	view.set_look("", "")
	view.free()

	# A picture buddy's hat reaches above its head, and turns round with it.
	var kori_brain := _standing_brain(kori, settings, clock, conductor, 800.0)
	var kori_view := MateView.new()
	kori_view.brain = kori_brain
	kori_view.use_character(kori)
	kori_view.character_height = 150.0
	kori_view.origin = Vector2(672.0, 615.0)
	_run([kori_brain], 0.2, now)
	var reach := {}
	for look: Array in [["", 1], ["witch", 1], ["witch", -1]]:
		kori_view.set_look(look[0], "")
		kori_brain.facing = look[1]
		RenderingServer.canvas_item_clear(kori_view.get_canvas_item())
		kori_view._draw()
		reach[look] = RenderingServer.debug_canvas_item_get_rect(kori_view.get_canvas_item())
	var head_top: float = reach[["", 1]].position.y
	var witch: Rect2 = reach[["witch", 1]]
	var turned: Rect2 = reach[["witch", -1]]
	var tall := HatArt.reach_of("witch", kori.hat_width) * 150.0
	_check(head_top - witch.position.y > 0.8 * tall and head_top - witch.position.y < 1.2 * tall + 10.0
		and absf(witch.position.y - turned.position.y) < 1.0 and absf((witch.end.x - 800.0 + 672.0) + (turned.position.x - 800.0 + 672.0)) < 4.0,
		"Kori's witch's hat reaches %.0f pixels above her head (%.0f tall), and turns round with her" % [head_top - witch.position.y, tall])
	kori_brain.hidden = true
	RenderingServer.canvas_item_clear(kori_view.get_canvas_item())
	kori_view._draw()
	_check(RenderingServer.debug_canvas_item_get_rect(kori_view.get_canvas_item()).size == Vector2.ZERO, "a mate hidden behind a bush shows no hat")
	kori_brain.hidden = false
	kori_brain.facing = 1

	# In a colour variant her picture is drawn through the variant's shader on a layer of its own,
	# with her shadow on another behind it; the hat and the rest are on the view as ever.
	kori_view.set_look("", "mint")
	var layers := kori_view.layers()
	_check(kori_view.has_layers() and layers[0].is_valid() and layers[1].is_valid() and kori_view.look() == ColourVariants.look("mint", kori),
		"Kori in mint is drawn on two layers of her own")
	for item: RID in layers + [kori_view.get_canvas_item()]:
		RenderingServer.canvas_item_clear(item)
	kori_view._draw()
	var picture := RenderingServer.debug_canvas_item_get_rect(layers[1])
	var shadow := RenderingServer.debug_canvas_item_get_rect(layers[0])
	var own := RenderingServer.debug_canvas_item_get_rect(kori_view.get_canvas_item())
	var clip := (kori as SpriteCharacter)._clip_for("idle")
	var s: float = 150.0 / float(kori.get("_idle_height")) * clip.scale
	var expected := MateRenderer.character_transform(kori, 150.0, kori_view.feet_in_window(), kori_brain.body, 1) \
			* Rect2(-clip.anchor_x * s, -clip.anchor_y * s, clip.frame_size.x * s, clip.frame_size.y * s)
	_check(picture.is_equal_approx(expected) and shadow.has_area() and shadow.position.y > picture.position.y and own.size == Vector2.ZERO,
		"her picture is on its layer where it would be on the view (%s, expected %s), her shadow behind it, and nothing else on the view" % [picture, expected])
	kori_view.set_look("crown", "mint")
	for item: RID in layers + [kori_view.get_canvas_item()]:
		RenderingServer.canvas_item_clear(item)
	kori_view._draw()
	_check(RenderingServer.debug_canvas_item_get_rect(kori_view.get_canvas_item()).has_area() and kori_view.layers()[1] == layers[1],
		"a hat on a mate in a colour is drawn on the view, over the layers, which stay")
	kori_view.set_look("crown", "")
	RenderingServer.canvas_item_clear(kori_view.get_canvas_item())
	kori_view._draw()
	_check(not kori_view.has_layers() and RenderingServer.debug_canvas_item_get_rect(kori_view.get_canvas_item()).has_area(),
		"back in her own colours the layers go, and she is drawn on the view again")
	kori_view.set_look("", "sky")
	kori_view.use_character(remix)
	_check(not kori_view.has_layers() and kori_view.look() == ColourVariants.look("sky", remix),
		"a buddy drawn in code in a colour needs no layers either")
	kori_view.use_character(kori)
	kori_view.free()  # (its layers with it: a canvas item left over would be "leaked at exit")

	# A resting mate wearing a hat, in a colour, is drawn as often as without them.
	var redraws := []
	for look: Array in [["", ""], ["top_hat", "lilac"]]:
		for character: CharacterBase in [remix, kori]:
			var resting := _standing_brain(character, settings, clock, conductor, 800.0)
			var still := MateView.new()
			still.brain = resting
			still.use_character(character)
			still.character_height = 150.0
			still.origin = Vector2(672.0, 615.0)
			still.whole_pixels = true
			still.set_look(look[0], look[1])
			var shown_now := still.picture()
			var count := 0
			for i in range(600):
				now[0] = 1000.0 + i / 60.0
				resting.update(1.0 / 60.0)
				var next := still.picture()
				if shown_now.looks_different(next):
					count += 1
					shown_now = next
			redraws.append(count)
			still.free()
	_check(redraws[0] == redraws[2] and redraws[1] == redraws[3] and redraws[0] > 0,
		"a mate standing about with a hat and in a colour is drawn again exactly as often as without (Remix %d and %d, Kori %d and %d times in 10 seconds)"
			% [redraws[0], redraws[2], redraws[1], redraws[3]])
	# Each mate keeps its own hat: twenty mates in hats of their own (every hat, at two sizes), drawn
	# one after the other again and again, have each hat worked out once, not on every drawing.
	var crowd: Array[MateView] = []
	for i in range(20):
		var wearer := MateView.new()
		wearer.brain = _standing_brain(kori, settings, clock, conductor, 100.0 + 70.0 * i)
		wearer.use_character(kori)
		wearer.character_height = 120.0 if i < HatArt.HATS.size() else 150.0
		wearer.set_look(HatArt.HATS[i % HatArt.HATS.size()], "")
		crowd.append(wearer)
	var crowd_worked := HatArt.worked_out
	for _i in range(3):
		for wearer in crowd:
			RenderingServer.canvas_item_clear(wearer.get_canvas_item())
			wearer._draw()
	crowd_worked = HatArt.worked_out - crowd_worked
	for wearer in crowd:
		wearer.free()
	_check(crowd_worked == 20, "twenty mates in hats of their own, drawn in turn three times over, have each hat worked out once (%d times)" % crowd_worked)

	# ---- Saved with the mate --------------------------------------------------------------------
	var mate := MateSettings.from_dict({"character": "kori", "hat": "crown", "colour": "mint"})
	var odd := MateSettings.from_dict({"character": "kori", "hat": "fedora", "colour": 5})
	var round_trip := MateSettings.from_dict(mate.to_dict())
	_check(mate.hat == "crown" and mate.colour == "mint" and odd.hat == "" and odd.colour == "" and round_trip.hat == "crown"
		and round_trip.colour == "mint" and MateSettings.new().hat == "" and MateSettings.new().colour == "",
		"a mate's hat and colours are saved with it; one it does not know is none")
	var real_file := AppSettings.file_path
	AppSettings.file_path = SCRATCH.path_join("hat_settings.json")
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	var saved := AppSettings.new()
	saved.mates = [MateSettings.from_dict({"character": "kori", "hat": "santa", "colour": "gold"}), MateSettings.new("remix")]
	saved.save(true)
	var back := AppSettings.load_from_disk()
	_check(back.mates.size() == 2 and back.mates[0].hat == "santa" and back.mates[0].colour == "gold" and back.mates[1].hat == "",
		"and kept in the settings file, each mate its own")
	DirAccess.remove_absolute(AppSettings.file_path)
	AppSettings.file_path = real_file

	# ---- A mate on the desktop -------------------------------------------------------------------
	var app := _quiet_app()
	var stage := _stage_on_two_screens(app, 600.0)
	app.stages.append(stage)
	var tall_before: int = stage.get("_stage_h")
	var above_before: int = stage.get("_feet_y")
	stage.set_hat("top_hat")
	var tall_after: int = stage.get("_stage_h")
	var above_after: int = stage.get("_feet_y")
	var h := stage.brain.height
	var room := kori.hat_height + HatArt.reach_of("top_hat", kori.hat_width) - 1.0
	var higher := MateView.TURNED_MIDDLE + stage.view.hat_reach() - 1.81
	_check(stage.settings.hat == "top_hat" and stage.view.hat == "top_hat" and tall_after > tall_before and higher > room
		and absf(above_after - above_before - higher * h) <= 1.5 and is_equal_approx(stage.view.hat_room(), room),
		"Hat > Top hat puts it on, and the window has more room above the feet: as much as the hat reaches above the mate's own height, and more for it turned part way over high in a somersault (%d to %d pixels tall)"
			% [tall_before, tall_after])
	# Room for a hat on a backflip, or bouncing high on the trampoline, with a hop on top.
	var cramped := PackedStringArray()
	for hat: String in HatArt.HATS:
		stage.set_hat(hat)
		var above := float(stage.get("_feet_y"))
		var highest := (maxf(0.6, MateBrain.TRAMPOLINE_LIFT + MateBrain.BOUNCE_HEIGHT.y) + maxf(1.0, kori.hat_height
			+ HatArt.reach_of(hat, kori.hat_width))) * h
		if highest > above:
			cramped.append(hat)
	_check(cramped.is_empty(), "every hat fits in the window, high in a backflip or on the trampoline: %s" % [cramped])
	# And in every pose that turns, leans, lifts or stretches it with the body: on its side, climbing up
	# a window, it points out to the side; upside down, in a cartwheel, at the floor; part way over, in
	# a somersault off the trampoline, up. Every move each buddy has, danced by a real brain at the
	# clock's tempo, as it is and poked; its actions; the trampoline, the bed, the stick, being petted,
	# fed, bumped, carried and thrown; somersaults poked a few frames into the flip; and the climb, for
	# every hat on eight buddies (Twiga's head is higher as she walks on her hind legs, Pebble's as it
	# dances, Biscuit's bobs up as he stands about and dashes to the side in his zoomies, Scarecrow's
	# sits low, and Ember's flame lower than she is tall, so no hat needs room above her). Each hat is
	# put on the mate bare-headed: one that needs no room above the mate gets a hat's window all the
	# same. Without a hat, the window is as it was.
	var spilt := PackedStringArray()
	var as_ever := PackedStringArray()
	for id: String in ["kori", "mochi", "biscuit", "remix", "twiga", "pebble", "scarecrow", "ember"]:
		stage.set_hat("")
		stage.set_character(id)
		var mate_h := stage.brain.height
		var bare_size := Vector2i(ceili(maxf(1.7 * mate_h, (stage.character.aspect_ratio + 1.0) * mate_h)), ceili(1.95 * mate_h))
		if stage.window.size != bare_size or int(stage.get("_feet_y")) != bare_size.y - roundi(0.14 * mate_h):
			as_ever.append("%s %s" % [id, stage.window.size])
		var poses := _hat_poses(stage.character, mate_h, settings, clock, conductor, now)
		for hat: String in HatArt.HATS:
			stage.set_hat("")
			stage.set_hat(hat)
			var out := _hat_outside(stage, poses)
			if out != "":
				spilt.append("%s's %s, %s" % [id, hat, out])
	stage.set_character("kori")
	_check(spilt.is_empty() and as_ever.is_empty(),
		"every hat stays inside the window as the mate dances, cartwheels, flips, somersaults off the trampoline, is poked, carried and thrown, and climbs, while a mate without one has the window it always had: %s %s"
			% [spilt, as_ever])
	# With "Click through empty space" off, the whole window takes clicks, but for the room below the
	# mate's shadow that only a hat reaches, swinging round in a cartwheel: the taskbar under it keeps
	# its clicks. Off Windows that room is left out of the part that takes clicks. On Windows, where
	# that part is all that is drawn too, a hole follows the pointer there instead: none while the
	# pointer is over the mate or its shadow, and below the shadow one with the pointer in it, cut off
	# at the shadow's end (or it would take a bite out of the shadow and the feet). Without a hat, all
	# of the window takes clicks, as ever. Both ways, whatever system the tests run on, at sizes from
	# half to three times, in tall hats and flat ones. (At half size a flat hat leaves a pixel or two
	# below the shadow, and a hole is kept a pixel inside the window: one pixel has room for none.)
	app.settings.click_through = false
	var clicks_wrong := PackedStringArray()
	var holes := 0
	for windows: bool in [false, true]:
		Platform.clips_drawing_for_tests = windows
		for id: String in ["kori", "remix", "pebble"]:
			stage.set_hat("")
			stage.set_character(id)
			for size: float in [0.5, 1.0, 1.25, 3.0]:
				stage.set_scale(size)
				for hat: String in ["", "witch", "party", "flowers", "bow"]:
					stage.set_hat(hat)
					stage.call("_apply_position")
					var size_px := stage.window.size
					var shadow_end := int(stage.get("_feet_y")) + roundi(0.14 * stage.brain.height)
					var feet := stage.view.feet_in_window()
					var which := "%s x%.2f in %s, the %s way" % [id, size, hat if hat != "" else "no hat", "Windows" if windows else "other"]
					if hat == "" and shadow_end != size_px.y:
						clicks_wrong.append("%s: the shadow ends at %d of %d" % [which, shadow_end, size_px.y])
					# The pointer over the mate, on the last row of its shadow, on the first row below it,
					# and on the lowest row a hole can have.
					for at: Vector2 in [feet - Vector2(0.0, 0.5 * stage.brain.height), Vector2(feet.x, shadow_end - 1),
							Vector2(feet.x, shadow_end), Vector2(feet.x, maxi(shadow_end, size_px.y - 2))]:
						if at.y >= size_px.y:
							continue  # (nothing below the shadow: a mate without a hat)
						stage.pointer_at = Vector2(stage.window.position) + at
						stage.call("_update_click_through", false)
						var polygon := stage.window.mouse_passthrough_polygon
						var hole := Rect2(polygon[5], polygon[7] - polygon[5]) if polygon.size() == 11 else Rect2()
						var fine := polygon.is_empty()
						if shadow_end < size_px.y and not windows:
							fine = polygon == MateStage.rect_polygon(Rect2i(0, 0, size_px.x, shadow_end))
						elif at.y >= shadow_end and shadow_end <= size_px.y - 2:
							fine = polygon.size() == 11 and hole.position.y >= shadow_end and hole.has_point(at)
							holes += 1
						if not fine:
							clicks_wrong.append("%s, the pointer at y %d (the shadow ends at %d of %d): %s"
								% [which, at.y, shadow_end, size_px.y, hole if polygon.size() == 11 else polygon])
			stage.set_scale(1.0)
	Platform.clips_drawing_for_tests = null
	app.settings.click_through = true
	stage.set_hat("")
	stage.set_character("kori")
	_check(clicks_wrong.is_empty() and holes > 0,
		"with click-through off, a mate in a hat lets clicks below its shadow through to the taskbar, where only the hat reaches: off Windows all that room, on Windows a hole round the pointer that stays below the shadow (%d holes); one without a hat takes them in all its window: %s"
			% [holes, clicks_wrong])
	# A mate perches only on a window whose top leaves room for its hat below the top of the screen.
	var faked := DesktopInfo.fake
	var ledge_y := stage.brain.top_y + ceilf(1.31 * h)
	DesktopInfo.fake = {"windows": [_window(7, Rect2i(roundi(stage.brain.foot_x) - 300, roundi(ledge_y), 600, 300))]}
	var perches := Perches.new()
	perches.update(0.0, PackedInt64Array(), true)
	stage.brain.ledges = perches
	stage.brain.place(stage.brain.foot_x, ledge_y - 0.5 * h)
	stage.set_hat("")
	var bare_lands := stage.brain.ground_below()
	stage.set_hat("party")
	var hatted_lands := stage.brain.ground_below()
	stage.brain.ledges = null
	stage.brain.place(stage.brain.foot_x, stage.brain.floor_y)
	perches.free()
	DesktopInfo.fake = faked
	stage.set_hat("bow")
	_check(bare_lands == ledge_y and hatted_lands == stage.brain.floor_y,
		"a window's top 1.31 heights below the top of the screen is a ledge for a mate without a hat, not for one in a party hat (%s, %s)"
			% [bare_lands, hatted_lands])
	# A crown on Ember's flame, which sits lower than Ember is tall, needs no room above her own
	# height. Put on her bare head, it still gives her a hat's window: room for it turned with her,
	# high in a somersault and upside down in a cartwheel.
	stage.set_hat("")
	stage.set_character("ember")
	var bare_ember := stage.window.size
	stage.set_hat("crown")
	var crowned := stage.window.size
	stage.call("_apply_layout")
	var ember := stage.character
	_check(ember.hat_height < 0.8 and ember.hat_height + HatArt.reach_of("crown", ember.hat_width) < 1.0
		and stage.view.hat_room() == 0.0 and crowned.y > bare_ember.y and stage.window.size == crowned,
		"a crown on Ember's flame, which sits lower than Ember is tall (%.2f + %.2f), needs no room above her own height, yet put on her it gives her a hat's window: %s, against %s without"
			% [ember.hat_height, HatArt.reach_of("crown", ember.hat_width), crowned, bare_ember])
	stage.set_hat("")
	stage.set_character("kori")
	stage.set_hat("bow")
	stage.set_colour("rose")
	_check(stage.settings.colour == "rose" and stage.view.colour == "rose" and stage.view.has_layers(), "Colour > Rose shows it in rose")
	var hats_offered := _submenu_texts(stage, Labels.text("menu.hat"))
	var colours_offered := _submenu_texts(stage, Labels.text("menu.colour"))
	var every_hat := [HatArt.shown_name("")]
	for hat: String in HatArt.HATS:
		every_hat.append(HatArt.shown_name(hat))
	var every_colour := [ColourVariants.shown_name("")]
	for variant: String in ColourVariants.VARIANTS:
		every_colour.append(ColourVariants.shown_name(variant))
	var offered := Array(hats_offered).filter(func(t: String) -> bool: return t != "")
	var offered_colours := Array(colours_offered).filter(func(t: String) -> bool: return t != "")
	_check(offered == every_hat and offered_colours == every_colour,
		"the menu has Hat and Colour, next to Size, with No hat and Its own colours first: %s %s" % [hats_offered, colours_offered])
	# A build without them: no menu items, and what is saved is not shown (but is kept).
	var original := BuddyConfig.current()
	BuddyConfig.use(_build_without(["hats", "colours"]))
	app.apply_settings()
	var texts := _menu_texts(stage)
	_check(not texts.has(Labels.text("menu.hat")) and not texts.has(Labels.text("menu.colour")) and stage.view.hat == ""
		and stage.view.colour == "" and not stage.view.has_layers() and stage.settings.hat == "bow" and stage.settings.colour == "rose"
		and int(stage.get("_stage_h")) == tall_before, "a build without hats and colours has neither in the menu, and shows none, though the mate keeps them")
	BuddyConfig.use(_build_without(["colours"]))
	app.apply_settings()
	_check(stage.view.hat == "bow" and stage.view.colour == "" and _menu_texts(stage).has(Labels.text("menu.hat"))
		and not _menu_texts(stage).has(Labels.text("menu.colour")), "with hats and no colours, the hat is back")
	BuddyConfig.use(original)
	app.apply_settings()
	_check(stage.view.colour == "rose", "and with both, the colours too")
	stage.set_hat("")
	stage.set_colour("")
	_check(int(stage.get("_stage_h")) == tall_before and not stage.view.has_layers(), "No hat and Its own colours put the mate back as it was")
	stage.window.free()
	app.library.close_all()
	app.free()

	# ---- The command line ------------------------------------------------------------------------
	var options := CommandLine.parse(PackedStringArray(["--hat", "Crown", "--colour", "mint"]))
	var bad := CommandLine.parse(PackedStringArray(["--hat", "fedora"]))
	var plain := CommandLine.parse(PackedStringArray(["--hat", "none", "--color", "own"]))
	_check(options.hat == "crown" and options.colour == "mint" and options.problem == "" and bad.problem.contains("--hat")
		and plain.hat == "none" and plain.colour == "own" and plain.problem == "",
		"--hat and --colour (or --color) take a hat and a colour variant, or none and own; anything else is refused")
	_check(CommandLine.help_text().contains("--hat") and not CommandLine.help_text(_build_without(["hats"])).contains("--hat")
		and not CommandLine.help_text(_build_without(["colours"])).contains("--colour"),
		"--help lists them only where the build has hats and colours")
	# They put on what the build has, for this run only (nothing changed in it is saved); in a build
	# without hats or colours, those do nothing at all, and what changes is saved as ever.
	var trying := BuddyDesktopApp.new()
	trying.options = options
	var build_now := BuddyConfig.current()
	var tried := []
	for off: Array in [["hats", "colours"], ["colours"], []]:
		var trier: MateSettings = trying.settings.mates[0]
		trier.hat = ""
		trier.colour = ""
		trying.settings.persist = true
		BuddyConfig.use(_build_without(off))
		trying.try_on_look()
		tried.append([trier.hat, trier.colour, trying.settings.persist])
	BuddyConfig.use(build_now)
	trying.settings.persist = false
	trying.free()
	_check(tried == [["", "", true], ["crown", "", false], ["crown", "mint", false]],
		"--hat crown --colour mint puts on what the build has, for this run only, and in a build without either, does nothing: %s" % [tried])
	library.close_all()


## Every pose of [param character], [param h] pixels tall, that its hat turns, leans, lifts or
## stretches with, each [body pose, facing, hat spot, hat turn, what it is doing], as a real brain
## strikes them at the tempo of [param clock] (which [param now] drives): every move it has (its own
## dances and the built-in ones), danced as they are and poked into hops, leans and dizziness; every
## action it has; turns on the trampoline poked into somersaults; the bed, the stick, petting, a treat
## and a bump; being carried fast to and fro, and thrown; somersaults poked again a few frames into
## the flip; and climbing up a window's side (on its side either way, with its walking clip).
func _hat_poses(character: CharacterBase, h: float, settings: AppSettings, clock: BeatClock, conductor: Conductor,
		now: Array) -> Array:
	if character is SpriteCharacter:
		(character as SpriteCharacter).load_now(true)
	var poses := []
	var doing := ["a move"]  # (what it is doing, said of each pose: see _hat_outside)
	var brain := _standing_brain(character, settings, clock, conductor, 800.0)
	brain.height = h
	var view := MateView.new()
	view.brain = brain
	view.use_character(character)
	view.character_height = h
	# A frame of it, as it moves on by itself: the pose is kept while the brain is in [param state]
	# (any state for -1), and false comes back once it is not.
	var step := func(state: int) -> bool:
		now[0] += 1.0 / 60.0
		brain.update(1.0 / 60.0)
		if state >= 0 and brain.state != state:
			return false
		var frame := view.current_frame()
		poses.append([brain.body.copy(), brain.facing, character.hat_spot(frame), character.hat_turn(frame), doing[0]])
		return true
	var settle := func() -> void:
		for _i in range(90):
			step.call(-1)
		brain.place(800.0, brain.floor_y)
	for move: DanceMove in brain.all_moves():
		for poking: int in [0, 23]:
			doing[0] = ("%s, poked" if poking > 0 else "%s") % move.id
			brain.start_dance([move] as Array[DanceMove])
			for i in range(60 * 30):
				if poking > 0 and i % poking == 7:
					brain.poke(0.8 if i % 2 == 0 else -0.8)
				if not step.call(MateBrain.State.DANCE):
					break
			settle.call()
	for action: ActionClip in brain.all_actions():
		doing[0] = action.id
		if brain.do_action(action.id):
			for i in range(60 * 30):
				if i % 29 == 5:
					brain.poke()
				if not step.call(MateBrain.State.ACT):
					break
		settle.call()
	doing[0] = "the trampoline"
	for every: int in [23, 11, 41]:
		if brain.bounce():
			for i in range(60 * 30):
				if i % every == 3 and brain.state == MateBrain.State.BOUNCE:
					brain.poke(0.9 if i % 2 == 0 else -0.9)
				step.call(-1)
				if brain.state != MateBrain.State.BOUNCE and brain.toy == MateBrain.Toy.NONE:
					break
		settle.call()
	doing[0] = "the bed, the stick, petting, a treat and a bump"
	if brain.go_to_bed():
		for _i in range(60 * 3):
			step.call(-1)
		brain.wake()
	settle.call()
	for side: int in [1, -1]:
		if brain.poke_with_stick(side):
			for _i in range(60 * 3):
				step.call(-1)
	brain.pet(true)
	for _i in range(60 * 2):
		step.call(-1)
	brain.feed()
	for _i in range(60 * 3):
		step.call(-1)
	brain.bump(1, 1.0)
	settle.call()
	doing[0] = "carried and thrown"
	brain.begin_drag()
	for i in range(60 * 3):
		brain.drag_to(800.0 + 4.0 * h * sin(i / 60.0 * 9.0), brain.floor_y - 2.0 * h)
		step.call(-1)
	brain.end_drag()
	for _i in range(60 * 4):
		step.call(-1)
	settle.call()
	# Somersaults off the trampoline, one after another, each way round: each poked again a few frames
	# into its flip, a frame later each time (from none to 33: it is in the air for about 35), on one
	# side then the other. The poke's hop, stretch and lean on top of the turn take the hat further
	# out to the side than the turn alone, and more so as the head bobs up, as Biscuit's does for a
	# while every few seconds. (A poke on the trampoline makes the next bounce the big one, which turns
	# over; the first is poked on the mat.) Kept while it turns.
	for facing: int in [-1, 1]:
		brain.facing = facing
		if not brain.bounce():
			continue
		var flips := 0
		var into := -1  # frames into the somersault it is turning now; -1 between them
		for _i in range(60 * 90):
			brain.bounce()  # (more bounces to come)
			if int(brain.get("_flip")) == 0:
				if into >= 0:
					flips += 1
					into = -1
				if int(brain.get("_bounce_part")) == 1 and not bool(brain.get("_boost")):
					brain.poke()
				if flips == 52:
					break
				now[0] += 1.0 / 60.0
				brain.update(1.0 / 60.0)
				continue
			into += 1
			if into == 0:
				doing[0] = "a somersault, poked %d frames into it" % (flips % 34)
			if into == flips % 34:
				brain.poke(-1.0 if flips % 2 == 0 else 1.0)
			step.call(-1)
		brain.put_toys_away()
		settle.call()
	view.free()
	var climbing := CharacterFrame.new()
	climbing.clip = "walk"
	for side: int in [1, -1]:
		for k in range(60):
			climbing.clip_time = maxf(character.clip_seconds("walk"), 1.0) * k / 60.0
			var body := BodyPose.new()
			body.facing = side
			body.spin = -90.0 * side
			poses.append([body, side, character.hat_spot(climbing), character.hat_turn(climbing), "climbing"])
	character.release_unused(0.0)  # (every clip was read for this: none need stay)
	return poses


## How far [param stage]'s hat goes out of its window, and in which pose, in the worst of [param poses]
## (see [method _hat_poses]), drawn as the mate's view draws it; "" if it never goes further out than
## its smooth rim.
func _hat_outside(stage: MateStage, poses: Array) -> String:
	stage.call("_apply_position")
	var view := stage.view
	var h := view.character_height
	var feet := view.feet_in_window()
	var room := Rect2(Vector2.ZERO, Vector2(stage.window.size)).grow(ShapeBatch.FEATHER)
	var outlines := {}  # the hat's width in whole pixels -> the outline round all its shapes
	var worst := 0.0
	var where := ""
	for pose: Array in poses:
		var spot: Vector4 = pose[2]
		if not spot.is_finite() or spot.z <= 0.0:
			continue
		var pixels := roundi(spot.z * h)
		if not outlines.has(pixels):
			var shapes := ShapeBatch.new()
			HatArt.add(shapes, view.hat, pixels, Transform2D.IDENTITY)
			outlines[pixels] = Geometry2D.convex_hull(shapes.vertices)
		var xform := MateRenderer.character_transform(stage.character, h, feet, pose[0], pose[1]) \
				* HatArt.place(spot, h, stage.character.natural_facing, pose[3])
		for corner: Vector2 in xform * (outlines[pixels] as PackedVector2Array):
			var out := maxf(maxf(room.position.x - corner.x, corner.x - room.end.x), maxf(room.position.y - corner.y, corner.y - room.end.y))
			if out > worst:
				worst = out
				where = "%.0f pixels out in %s, spun %.0f degrees" % [out, pose[4], (pose[0] as BodyPose).spin]
	return where


func _test_petting_and_treats() -> void:
	print("Petting, treats and pokes")
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var kori := library.load_character("kori")
	var settings := _quiet_settings()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var brain := _standing_brain(kori, settings, clock, conductor, 800.0)
	var events: Array = []
	brain.happened.connect(func(what: String, detail: String) -> void: events.append([what, detail]))
	_run([brain], 0.5, now)

	# Petting.
	_check(brain.pet() and brain.state == MateBrain.State.PET and brain.is_petted() and events.count(["pet", ""]) == 1,
		"a stroke pets the mate, and it says so")
	_run([brain], 0.5, now)
	brain.pet()
	_run([brain], 0.5, now)
	brain.pet()
	var hearts := 0
	for p in brain.particles.items:
		hearts += 1 if p.kind == Particle.Kind.HEART else 0
	_check(brain.state == MateBrain.State.PET and events.count(["pet", ""]) == 1 and hearts > 0,
		"more strokes keep it petted, with hearts, and count as one petting")
	_run([brain], MateBrain.PET_LINGER + 0.5, now)
	_check(brain.state == MateBrain.State.IDLE and is_equal_approx(brain.foot_y, 900.0), "a moment after the last stroke it goes back to standing about")
	brain.pet(true)
	_run([brain], MateBrain.PET_LINGER + 0.3, now)
	_check(brain.state == MateBrain.State.PET and events.count(["pet", ""]) == 2, "Pet in the menu lasts longer than a stroke")
	_run([brain], 2.0, now)
	brain.sleep()
	events.clear()
	_check(brain.pet() and brain.state == MateBrain.State.SLEEP and events == [["pet", ""]], "a sleeping mate is petted in its sleep, and sleeps on")
	brain.wake()
	brain.begin_drag()
	_check(not brain.pet() and not brain.feed() and brain.state == MateBrain.State.DRAG, "a mate being carried cannot be petted or fed")
	brain.end_drag()
	_run([brain], 1.0, now)

	# Treats.
	events.clear()
	_check(brain.feed("apple") and brain.state == MateBrain.State.EAT and brain.eating() == "apple" and events == [["treat", "apple"]],
		"a treat is eaten, and the mate says which")
	var treat: Particle = null
	for p in brain.particles.items:
		if p.kind == Particle.Kind.TREAT:
			treat = p
	_check(treat != null and treat.variant == 1 and treat.y < brain.foot_y - brain.height, "the apple appears above its head")
	_check(not brain.feed("biscuit"), "one treat at a time")
	_check(brain.pet() and brain.state == MateBrain.State.EAT and brain.eating() == "apple", "petted while it eats, it finishes its treat")
	var crumbs := 0
	var most_bites := 0
	for i in range(roundi(MateBrain.EAT_SECONDS * 60.0) + 30):
		now[0] += 1.0 / 60.0
		brain.update(1.0 / 60.0)
		for p in brain.particles.items:
			crumbs += 1 if p.kind == Particle.Kind.CRUMB and p.age() < 0.05 else 0
		if treat != null:
			most_bites = maxi(most_bites, treat.bites)
	var treat_left := false
	for p in brain.particles.items:
		treat_left = treat_left or p.kind == Particle.Kind.TREAT
	_check(most_bites == 3 and crumbs > 0 and not treat_left and brain.state == MateBrain.State.IDLE,
		"it eats it in three bites, with crumbs, and goes back to standing about (%d bites)" % most_bites)

	# Moods: full up after three treats.
	_check(is_equal_approx(brain.fullness(), 1.0) or brain.fullness() > 0.9, "one treat in, it is a little full (%.2f)" % brain.fullness())
	for i in range(2):
		brain.feed()
		_run([brain], MateBrain.EAT_SECONDS + 0.2, now)
	events.clear()
	_check(brain.is_full() and not brain.feed("cupcake") and events == [["full", "cupcake"]] and brain.state != MateBrain.State.EAT,
		"after three treats it is full up, shakes its head at another, and says so")
	for i in range(roundi(MateBrain.DIGEST_SECONDS * 10.0 / 1.2)):
		brain.update(0.1)
	_check(not brain.is_full() and brain.feed("cupcake"), "a while later it has room for one more")
	_run([brain], MateBrain.EAT_SECONDS + 0.2, now)

	# Moods: dizzy after too many pokes.
	events.clear()
	for i in range(MateBrain.DIZZY_POKES):
		brain.poke()
		_run([brain], 0.2, now)
	_check(brain.is_dizzy() and events.count(["dizzy", ""]) == 1 and brain.limbs.face == LimbPose.Face.DIZZY,
		"poked again and again, it gets dizzy: %s" % [events])
	brain.pet()
	_check(not brain.is_dizzy(), "a pat puts that right")
	_run([brain], 3.0, now)
	events.clear()
	for i in range(MateBrain.DIZZY_POKES):
		brain.poke()
		_run([brain], MateBrain.DIZZY_WINDOW / (MateBrain.DIZZY_POKES - 1) + 0.05, now)
	_check(not brain.is_dizzy() and not events.has(["dizzy", ""]),
		"as many pokes, spread out so the first is old by the last, never make it dizzy: %s" % [events])

	# Moods switched off by the player, or left out of the build.
	settings.moods = false
	var fed := 0
	for i in range(5):
		fed += 1 if brain.feed() else 0
		_run([brain], MateBrain.EAT_SECONDS + 0.2, now)
	for i in range(MateBrain.DIZZY_POKES * 2):
		brain.poke()
		_run([brain], 0.1, now)
	_check(fed == 5 and not brain.is_full() and not brain.is_dizzy() and is_equal_approx(brain.fullness(), 0.0),
		"with moods switched off it eats every treat and never gets dizzy")
	settings.moods = true
	var original := BuddyConfig.current()
	BuddyConfig.use(_build_without(["moods"]))
	fed = 0
	for i in range(4):
		fed += 1 if brain.feed() else 0
		_run([brain], MateBrain.EAT_SECONDS + 0.2, now)
	_check(fed == 4 and not brain.is_full(), "and so it does in a build without moods, whatever the player's switch says")
	BuddyConfig.use(original)

	# With effects off the treat is still there (it is what is eaten), but no crumbs or hearts.
	settings.effects = false
	settings.moods = false
	brain.particles.clear()
	brain.feed("biscuit")
	var kinds := {}
	for i in range(roundi(MateBrain.EAT_SECONDS * 60.0)):
		now[0] += 1.0 / 60.0
		brain.update(1.0 / 60.0)
		for p in brain.particles.items:
			kinds[p.kind] = true
	_check(kinds.has(Particle.Kind.TREAT) and not kinds.has(Particle.Kind.CRUMB) and not kinds.has(Particle.Kind.HEART),
		"with notes and sparkles off, the treat is still drawn, without crumbs or hearts")
	settings.effects = true
	settings.moods = true

	# A poke leans away from where it landed.
	var leans := []
	for side: float in [1.0, -1.0]:
		var poked := _standing_brain(kori, _quiet_settings(), clock, conductor, 800.0, 3)
		_run([poked], 0.5, now)
		poked.poke(side)
		_run([poked], 0.1, now)
		leans.append(poked.body.lean)
	_check(leans[0] < -1.0 and leans[1] > 1.0, "a poke on its right makes it lean left, and on its left, right: %s" % [leans])

	# The treat is held at the mouth, which a buddy's character.json can say.
	_check(kori.mouth.is_equal_approx(Vector2(-0.08, 0.35)) and library.load_character("ember").mouth.is_equal_approx(Vector2(0.0, 0.28))
		and library.load_character("remix").mouth.is_equal_approx(Vector2(0.0, 0.64)),
		"each buddy says where its mouth is (Kori's is low on its cube, Ember's lower still)")
	# Every picture buddy that comes with the app says where its mouth is (a drawn one, like Remix,
	# says so in its own code), so no treat is held at the usual spot, on a nose or a chin.
	var no_mouth := PackedStringArray()
	for info in library.available():
		var pack: String = info.folder.path_join("character.json")
		if info.is_bundled() and FileAccess.file_exists(pack) and not BuddyConfig.read_json_object(pack).has("mouth"):
			no_mouth.append(info.id)
	_check(no_mouth.is_empty(), "every picture buddy that comes with the app says where its mouth is (not: %s)" % ", ".join(no_mouth))
	var at_mouth := _standing_brain(kori, _quiet_settings(), clock, conductor, 800.0)
	at_mouth.update(1.0 / 60.0)
	at_mouth.feed("biscuit")
	_run([at_mouth], MateBrain.EAT_DROP + 0.1, now)
	var held: Particle = null
	for p in at_mouth.particles.items:
		if p.kind == Particle.Kind.TREAT:
			held = p
	var want := Vector2(at_mouth.foot_x + at_mouth.facing * -0.08 * 150.0, 900.0 - 0.35 * 150.0)
	_check(held != null and Vector2(held.x, held.y).distance_to(want) < 0.05 * 150.0,
		"and the treat is eaten there (%s, wanted %s)" % [Vector2(held.x, held.y) if held != null else Vector2.INF, want])
	var packs := SCRATCH.path_join("mouths")
	var problems := PackedStringArray()
	for case: Array in [["[0.1, 0.7]", Vector2(0.1, 0.7)], ["\"nonsense\"", CharacterBase.DEFAULT_MOUTH],
			["[0.1]", CharacterBase.DEFAULT_MOUTH], ["[-9, 9]", Vector2(-1.0, 1.5)]]:
		DirAccess.make_dir_recursive_absolute(packs)
		var picture := Image.create_empty(20, 40, false, Image.FORMAT_RGBA8)
		picture.fill(Color.ORANGE)
		picture.save_png(packs.path_join("idle.png"))
		var file := FileAccess.open(packs.path_join("character.json"), FileAccess.WRITE)
		file.store_string("{\"mouth\": %s}" % case[0])
		file.close()
		var made: Variant = SpritePackLoader.load_pack("mouths", packs)
		if not made is SpriteCharacter or not (made as SpriteCharacter).mouth.is_equal_approx(case[1]):
			problems.append("%s gave %s" % [case[0], (made as SpriteCharacter).mouth if made is SpriteCharacter else made])
		if made is SpriteCharacter:
			(made as SpriteCharacter).close()
	_check(problems.is_empty(), "\"mouth\" in character.json is read, kept in reach, and a value that is not two numbers is ignored: %s" % [problems])

	# Dizzy, three stars go round its head, and go when it gets over it.
	var stars := _standing_brain(kori, _quiet_settings(), clock, conductor, 800.0)
	for i in range(MateBrain.DIZZY_POKES):
		stars.poke()
		_run([stars], 0.3, now)
	var count_stars := func() -> int:
		var n := 0
		for p in stars.particles.items:
			n += 1 if p.kind == Particle.Kind.STAR else 0
		return n
	var while_dizzy: int = count_stars.call()
	_run([stars], MateBrain.DIZZY_SECONDS + 0.5, now)
	_check(while_dizzy == 3 and not stars.is_dizzy() and count_stars.call() == 0,
		"dizzy, three stars go round its head (%d), and they go when it gets over it" % while_dizzy)

	# Interrupted: picked up while eating, the treat goes.
	var carried := _standing_brain(kori, _quiet_settings(), clock, conductor, 800.0)
	_run([carried], 0.3, now)
	var given := carried.feed("apple")
	_run([carried], 0.5, now)
	var treat_before := false
	for p in carried.particles.items:
		treat_before = treat_before or p.kind == Particle.Kind.TREAT
	carried.begin_drag()
	_run([carried], 0.1, now)
	treat_left = false
	for p in carried.particles.items:
		treat_left = treat_left or p.kind == Particle.Kind.TREAT
	_check(given and treat_before and not treat_left and carried.eating() == "",
		"picked up in the middle of a treat, the treat goes (given %s, there before %s)" % [given, treat_before])
	carried.end_drag()

	# Every buddy, drawn in code or made of pictures, can be petted and fed with no pictures of its own.
	var broken := PackedStringArray()
	for info in library.available():
		var each := _standing_brain(library.load_character(info.id), _quiet_settings(), clock, conductor, 800.0)
		_run([each], 0.3, now)
		var ok := each.pet(true)
		_run([each], 0.3, now)
		ok = ok and each.state == MateBrain.State.PET and each.clip() == "idle"
		_run([each], MateBrain.PET_FROM_MENU + 0.5, now)
		ok = ok and each.state == MateBrain.State.IDLE and each.feed()
		_run([each], 0.3, now)
		ok = ok and each.state == MateBrain.State.EAT and each.clip() == "idle"
		_run([each], MateBrain.EAT_SECONDS + 0.5, now)
		ok = ok and each.state == MateBrain.State.IDLE and is_equal_approx(each.foot_y, 900.0) and is_finite(each.foot_x)
		if not ok:
			broken.append(info.id)
	_check(library.available().size() >= 16 and broken.is_empty(), "all %d buddies can be petted and fed: not %s" % [library.available().size(), broken])

	# A buddy may have its own clips for them.
	_check(SpritePackLoader.normalise_key("react_pet")[0] == "react_pet" and SpritePackLoader.normalise_key("React Eat_4x1")
		== ["react_eat", 4, 1], "react_pet and react_eat are clips for petting and eating, not dances")
	var own := ReactingCharacter.new()
	var reacting := _standing_brain(own, _quiet_settings(), clock, conductor, 800.0)
	reacting.update(1.0 / 60.0)
	reacting.pet()
	reacting.update(1.0 / 60.0)
	var pet_clip := reacting.clip()
	_run([reacting], 3.0, now)
	reacting.feed()
	reacting.update(1.0 / 60.0)
	_check(pet_clip == "react_pet" and reacting.clip() == "react_eat" and own.prepared.has("react_pet") and own.prepared.has("react_eat"),
		"a buddy with its own react_pet and react_eat clips shows those (%s, %s)" % [pet_clip, reacting.clip()])
	# Its own clip moves as drawn: no rocking, squashing or hopping on top, though the treat is
	# still bitten and the hearts still come.
	var most_lean := 0.0
	var most_squash := 0.0
	var highest := 0.0
	var bitten := 0
	var hearted := false
	var own_treat: Particle = null
	# (Measured once the pose has settled from standing, which breathes, until the treat is eaten.)
	for i in range(roundi((MateBrain.EAT_SECONDS + 0.3) * 60.0)):
		now[0] += 1.0 / 60.0
		reacting.update(1.0 / 60.0)
		var into := (i + 2) / 60.0
		if into > 0.35 and into < MateBrain.EAT_SECONDS - 0.05:
			most_lean = maxf(most_lean, absf(reacting.body.lean))
			most_squash = maxf(most_squash, absf(reacting.body.scale_y - 1.0))
			highest = maxf(highest, absf(reacting.body.y))
		for p in reacting.particles.items:
			own_treat = p if p.kind == Particle.Kind.TREAT else own_treat
			hearted = hearted or p.kind == Particle.Kind.HEART
		if own_treat != null:
			bitten = maxi(bitten, own_treat.bites)
	reacting.pet(true)
	for i in range(90):
		now[0] += 1.0 / 60.0
		reacting.update(1.0 / 60.0)
		if i > 20:
			most_lean = maxf(most_lean, absf(reacting.body.lean))
			most_squash = maxf(most_squash, absf(reacting.body.scale_y - 1.0))
	_check(most_lean < 0.01 and most_squash < 0.001 and highest < 0.001 and bitten == 3 and hearted,
		"and they play as drawn: nothing rocks, squashes or hops them (lean %.2f, squash %.3f, hop %.3f), while the treat is bitten (%d) and hearts come"
		% [most_lean, most_squash, highest, bitten])

	# A treat wakes a napping mate, which then stays up a while, as after a click.
	var napper := _standing_brain(kori, _quiet_settings(), clock, conductor, 800.0)
	_run([napper], 0.3, now)
	napper.set("_awake", 1000.0)
	napper.sleep()
	var woke := napper.feed()
	_check(woke and napper.state == MateBrain.State.EAT and float(napper.get("_awake")) < 1.0,
		"a treat wakes a napping mate, and it stays up a while before it naps again")

	# The hop of a cheer is straight up, however the last poke leaned.
	var hopper := _standing_brain(kori, _quiet_settings(), clock, conductor, 800.0)
	_run([hopper], 0.5, now)
	hopper.poke(1.0)
	_run([hopper], 1.5, now)
	hopper.cheer()
	_run([hopper], 0.1, now)
	_check(absf(hopper.body.lean) < 1.0, "a cheer hops straight up, not leaning the way an old poke did (%.1f)" % hopper.body.lean)

	# Getting over being dizzy, the sway eases off rather than stopping with a jump.
	var swaying := _standing_brain(kori, _quiet_settings(), clock, conductor, 800.0)
	_run([swaying], 0.3, now)
	for i in range(MateBrain.DIZZY_POKES):
		swaying.poke()
		_run([swaying], 0.3, now)
	var was := swaying.body.lean
	var biggest_step := 0.0
	for i in range(roundi((MateBrain.DIZZY_SECONDS + 1.0) * 60.0)):
		now[0] += 1.0 / 60.0
		swaying.update(1.0 / 60.0)
		biggest_step = maxf(biggest_step, absf(swaying.body.lean - was))
		was = swaying.body.lean
	_check(not swaying.is_dizzy() and biggest_step < 2.0, "the dizzy sway eases off (%.2f degrees in a frame at most)" % biggest_step)

	# The stroke of a hand, told from the pointer passing by.
	var strokes := StrokeDetector.new()
	var passing := 0
	for i in range(40):
		passing += 1 if strokes.motion(Vector2(i * 8.0, 300.0 + (i % 2)), 150.0, i * 16) else 0
	var to_and_fro := []
	strokes.reset()
	var t := 1000
	for turn in range(5):
		for step in range(6):
			var x := 400.0 + (step * 8.0 if turn % 2 == 0 else 40.0 - step * 8.0)
			t += 16
			if strokes.motion(Vector2(x, 300.0), 150.0, t):
				to_and_fro.append(turn)
	var trembling := 0
	strokes.reset()
	for i in range(60):
		trembling += 1 if strokes.motion(Vector2(400.0 + (i % 2) * 6.0, 300.0), 150.0, 5000 + i * 16) else 0
	var slow := 0
	strokes.reset()
	for i in range(10):
		slow += 1 if strokes.motion(Vector2(400.0 + (i % 2) * 60.0, 300.0), 150.0, 9000 + i * 900) else 0
	_check(passing == 0 and trembling == 0 and slow == 0, "passing over the mate, a trembling hand or very slow moves are not petting (%d, %d, %d)" % [passing, trembling, slow])
	_check(to_and_fro == [3, 4], "stroking to and fro is: from the third turn on, every turn is a stroke (%s)" % [to_and_fro])
	# A pass with hitches: the hand stops, goes back a pixel, and goes on.
	var hitched := 0
	strokes.reset()
	var hx := 300.0
	for i in range(60):
		hx += -1.0 if i % 6 == 5 else 8.0
		hitched += 1 if strokes.motion(Vector2(hx, 300.0), 150.0, 12000 + i * 16) else 0
	# A pass that waves up and down on its way across.
	var waving := 0
	strokes.reset()
	for i in range(64):
		var leg := i % 16
		var wy := (leg * 3.0) if leg < 8 else (48.0 - leg * 3.0)
		waving += 1 if strokes.motion(Vector2(200.0 + i * 8.0, 300.0 + wy), 150.0, 14000 + i * 16) else 0
	_check(hitched == 0 and waving == 0, "nor is a pass that hitches back a pixel now and then, or waves up and down on its way across (%d, %d)" % [hitched, waving])
	# Stroking on a slant, corner to corner, counts.
	var slanted := []
	strokes.reset()
	t = 16000
	for turn in range(5):
		for step in range(6):
			var d := step * 8.0 if turn % 2 == 0 else 40.0 - step * 8.0
			t += 16
			if strokes.motion(Vector2(400.0 + d, 300.0 + d), 150.0, t):
				slanted.append(turn)
	_check(slanted == [3, 4], "stroking on a slant is stroking too (%s)" % [slanted])
	var notches := []
	for i in range(5):
		notches.append(strokes.wheel(20000 + i * 100))
	_check(notches == [false, false, true, true, true] and not strokes.wheel(30000), "three turns of the wheel in a row pet it too; one alone does not")
	# A touchpad sends a stream of little scrolls: those close together are one turn of the wheel.
	var pans := []
	strokes.reset()
	for i in range(12):
		pans.append(strokes.pan(40000 + i * 40))
	_check(pans == [false, false, false, false, false, false, true, false, false, true, false, false],
		"a touchpad's little scrolls, 40 ms apart, are a turn of the wheel every 120 ms: the third and fourth pet it (%s)" % [pans])
	library.close_all()


## A character with clips of its own for petting and eating (and nothing else), for the checks.
class ReactingCharacter extends CharacterBase:
	var prepared := PackedStringArray()

	func _init() -> void:
		id = "reacting"
		display_name = "Reacting"

	func has_clip(clip: String) -> bool:
		return clip == MateBrain.PET_CLIP or clip == MateBrain.EAT_CLIP

	func prepare(clip: String) -> void:
		prepared.append(clip)


func _test_gestures() -> void:
	print("Gestures: petting, treats and the old ones, side by side")
	var app := _quiet_app()
	app.achievements = Achievements.load_all()
	app.achievements.persist = false
	var stage := _stage_on_two_screens(app, 800.0)
	var brain := stage.brain
	var events: Array = []
	brain.happened.connect(func(what: String, _detail: String) -> void: events.append(what))
	var body := stage._body_rect()
	var middle := body.get_center()

	# Stroking it to and fro with no button held pets it. On the desktop the stage watches where the
	# pointer is on the screen, each frame it is near (a mate's window may never be told it moved).
	var hover := func(local: Vector2) -> void:
		stage.pointer_at = local + stage.view.origin
		stage._process(1.0 / 60.0)
	var stroke := func() -> void:
		for turn in range(5):
			for step in range(6):
				var dx := (step * 10.0) if turn % 2 == 0 else (50.0 - step * 10.0)
				hover.call(middle + Vector2(dx - 25.0, 0.0))
				OS.delay_msec(2)
	stroke.call()
	_check(brain.state == MateBrain.State.PET and events.has("pet"), "stroking the mate to and fro with the pointer pets it")
	for i in range(150):
		stage._process(1.0 / 60.0)
	# The pointer coming from outside and passing over it once does not.
	events.clear()
	hover.call(body.position - Vector2(10.0, 10.0))
	for i in range(30):
		hover.call(Vector2(body.position.x + i * body.size.x / 30.0, middle.y))
	_check(not events.has("pet") and brain.state != MateBrain.State.PET, "the pointer passing over it does not")
	# Nor does the mate moving to and fro under a pointer that stays still (its window moves, so the
	# pointer moves across the window, but not across the screen).
	var still := middle + stage.view.origin
	var start_x := brain.foot_x
	for turn in range(5):
		for step in range(6):
			var dx := (step * 10.0) if turn % 2 == 0 else (50.0 - step * 10.0)
			brain.place(start_x + dx - 25.0, brain.floor_y)
			stage.pointer_at = still
			stage._process(1.0 / 60.0)
			OS.delay_msec(2)
	brain.place(start_x, brain.floor_y)
	for i in range(5):
		stage._process(1.0 / 60.0)
	_check(not events.has("pet"), "nor the mate swaying to and fro under a still pointer")
	# Nor moving over it with a button held (carrying something else across it).
	stage.buttons = MOUSE_BUTTON_MASK_LEFT
	stroke.call()
	stage.buttons = 0
	_check(not events.has("pet"), "nor stroking it with a button held")
	# On the desktop the window's own reports of the pointer moving are left out of it: the
	# pointer is watched instead, and counting both would count strokes twice.
	for turn in range(5):
		for step in range(6):
			var e := InputEventMouseMotion.new()
			e.position = middle + Vector2(((step * 10.0) if turn % 2 == 0 else (50.0 - step * 10.0)) - 25.0, 0.0)
			stage._unhandled_input(e)
			OS.delay_msec(2)
	_check(not events.has("pet"), "and on the desktop the window's own reports of the pointer moving do not count")
	# Nor with petting switched off.
	app.settings.petting = false
	stroke.call()
	_check(not events.has("pet"), "nor does stroking it, with petting switched off")
	app.settings.petting = true
	# The wheel.
	var wheel := func() -> void:
		for i in range(4):
			var e := InputEventMouseButton.new()
			e.button_index = MOUSE_BUTTON_WHEEL_DOWN
			e.pressed = true
			e.position = middle
			stage._unhandled_input(e)
	wheel.call()
	_check(events.has("pet"), "rolling the wheel over it pets it")
	for i in range(200):
		stage._process(1.0 / 60.0)
	# A Mac's touchpad or Magic Mouse sends pan gestures instead.
	events.clear()
	for i in range(4):
		var e := InputEventPanGesture.new()
		e.position = middle
		e.delta = Vector2(0.0, 1.5)
		stage._unhandled_input(e)
		OS.delay_msec(int(StrokeDetector.PAN_STEP * 1000.0) + 15)
	_check(events.has("pet"), "scrolling over it on a touchpad pets it too")
	for i in range(200):
		stage._process(1.0 / 60.0)

	# A middle-click gives a treat; not where the build has none.
	var middle_click := func() -> void:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_MIDDLE
		e.pressed = true
		e.position = middle
		stage._unhandled_input(e)
	events.clear()
	middle_click.call()
	_check(brain.state == MateBrain.State.EAT and events.has("treat"), "a middle-click gives it a treat")
	for i in range(200):
		stage._process(1.0 / 60.0)
	var original := BuddyConfig.current()
	BuddyConfig.use(_build_without(["feeding", "petting"]))
	events.clear()
	middle_click.call()
	stroke.call()
	wheel.call()
	_check(events.is_empty() and brain.state == MateBrain.State.IDLE, "in a build without petting and treats, neither gesture does anything: %s" % [events])
	BuddyConfig.use(original)

	# Inside a room (a phone, the web, --inside), the window is the room and stays put: its own
	# reports of the pointer moving are watched, and only while no button is held.
	var room_app := _quiet_app()
	room_app.room = MateRoom.new()
	var room_window := Window.new()
	var room := MateStage.new()
	room.setup(room_app, room_window, MateSettings.new("kori"))
	room._update_world()
	room.brain.place(300.0, room.brain.floor_y)
	room.brain.wake()
	for i in range(10):
		room._process(1.0 / 60.0)
	var room_events: Array = []
	room.brain.happened.connect(func(what: String, _detail: String) -> void: room_events.append(what))
	var room_middle := room._body_rect().get_center()
	var room_stroke := func(mask: int) -> void:
		for turn in range(5):
			for step in range(6):
				var e := InputEventMouseMotion.new()
				e.position = room_middle + Vector2(((step * 10.0) if turn % 2 == 0 else (50.0 - step * 10.0)) - 25.0, 0.0)
				e.button_mask = mask
				room._unhandled_input(e)
				OS.delay_msec(2)
	room_stroke.call(MOUSE_BUTTON_MASK_LEFT)
	var carried_over := room_events.has("pet")
	room_stroke.call(0)
	_check(not carried_over and room_events.has("pet"),
		"in a room, stroking a mate pets it, but a finger or a held button moving over it (carrying another) does not")
	room.free()
	room_window.free()
	room_app.room.free()
	room_app.library.close_all()
	room_app.free()

	# The old gestures are as they were: a click pokes, a double-click dances, a drag carries.
	var press := func(down: bool) -> void:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		e.position = middle
		stage._unhandled_input(e)
	stage.pointer_at = Vector2(brain.foot_x, brain.foot_y - 60.0)
	stage.buttons = MOUSE_BUTTON_MASK_LEFT
	events.clear()
	press.call(true)
	stage._process(1.0 / 60.0)
	press.call(false)
	_check(events == ["poke"], "a click still pokes, and only pokes: %s" % [events])
	press.call(true)
	_check(brain.is_dancing(), "a double-click still dances")
	press.call(false)
	brain.stop_dance()
	OS.delay_msec(MateStage.DOUBLE_CLICK_MS + 50)
	for i in range(30):
		stage._process(1.0 / 60.0)
	press.call(true)
	for i in range(5):
		stage.pointer_at += Vector2(20.0, -10.0)
		stage._process(1.0 / 60.0)
	_check(brain.state == MateBrain.State.DRAG, "a drag still carries it")
	stage.buttons = 0
	press.call(false)
	_check(brain.state == MateBrain.State.FALL or brain.state == MateBrain.State.IDLE, "and letting go drops it")
	for i in range(120):
		stage._process(1.0 / 60.0)

	# The menu: Pet and Give a treat where the build and the player have them, and nothing otherwise.
	var texts := _menu_texts(stage)
	_check(texts.has("Pet") and _submenu_texts(stage, "Give a treat") == PackedStringArray(["Biscuit", "Apple", "Cupcake", "Carrot"])
		and texts.has("Remind me to take breaks"), "the menu has Pet, and Give a treat with four treats: %s" % [_submenu_texts(stage, "Give a treat")])
	# The toys: each in the menu while the build and the player have it.
	var toys := ["Poke with a stick", "Go to bed", "Bounce on the trampoline"]
	var missing_toys := toys.filter(func(t: String) -> bool: return not texts.has(t))
	app.settings.bed = false
	var no_bed := _menu_texts(stage)
	app.settings.bed = true
	BuddyConfig.use(_build_without(["stick", "bed", "trampoline"]))
	var no_toys := _menu_texts(stage)
	BuddyConfig.use(original)
	_check(missing_toys.is_empty() and not no_bed.has("Go to bed") and no_bed.has("Bounce on the trampoline")
		and toys.all(func(t: String) -> bool: return not no_toys.has(t)) and no_toys.has("Take a nap"),
		"the menu has the toys, a switched-off one is left out, and a build without them has none: %s" % [missing_toys])
	brain.go_to_bed()
	var in_bed := _menu_texts(stage)
	brain.wake()
	brain.bounce()
	var bouncing := _menu_texts(stage)
	brain.stop_dance()
	brain.put_toys_away()
	_check(not in_bed.has("Go to bed") and in_bed.has("Bounce on the trampoline") and not bouncing.has("Bounce on the trampoline")
		and bouncing.has("Go to bed"), "in bed, Go to bed is not offered again; on the trampoline, nor is bouncing")
	app.settings.trampoline = false
	brain.bounce()
	app.stages.append(stage)  # (for the moment: the app looks at its mates' toys)
	app.apply_settings()
	app.stages.erase(stage)
	app.settings.trampoline = true
	_check(not brain.toy_out() and brain.state != MateBrain.State.BOUNCE, "switching the trampoline off puts away one that is out")
	for i in range(60):
		stage._process(1.0 / 60.0)
	app.settings.petting = false
	texts = _menu_texts(stage)
	_check(not texts.has("Pet") and texts.has("Give a treat"), "the player can switch Pet out of the menu")
	app.settings.petting = true
	BuddyConfig.use(_build_without(["feeding", "petting", "moods"]))
	texts = _menu_texts(stage)
	BuddyConfig.use(original)
	_check(not texts.has("Pet") and not texts.has("Give a treat") and not texts.has("Cupcake") and not texts.has("Apple") and texts.has("Sit down"),
		"a build without them has no trace of them in the menu: %s" % [texts])
	# Break reminders follow the build, even while the app runs (a DLC bought or given back).
	var had := app.break_reminders() != null
	BuddyConfig.use(_build_without(["break_reminders"]))
	var without_breaks := _menu_texts(stage)
	var gone := app.break_reminders() == null and app.breaks == null
	BuddyConfig.use(original)
	_check(had and gone and not without_breaks.has("Remind me to take breaks") and _menu_texts(stage).has("Remind me to take breaks")
		and app.breaks != null, "the app has break reminders, and their menu item, only while the build has them")

	# What they do counts towards the achievements (on top of what the gestures above earned).
	var before := {}
	for stat: String in ["pets", "treats", "full_ups", "dizzies"]:
		before[stat] = app.achievements.value(stat)
	app.achievements.saw("treats_seen", "biscuit")
	var seen_before := app.achievements.value("treats_seen")
	var perches_before := app.achievements.value("perches")
	for what: Array in [["pet", ""], ["treat", "apple"], ["treat", "apple"], ["treat", "cupcake"], ["treat", "carrot"], ["full", "apple"], ["dizzy", ""],
			["perch", ""]]:
		app.on_mate_event(what[0], what[1], brain)
	_check(app.achievements.value("pets") == before["pets"] + 1 and app.achievements.value("treats") == before["treats"] + 4
		and app.achievements.value("treats_seen") == 4 and seen_before <= 2
		and app.achievements.value("full_ups") == before["full_ups"] + 1 and app.achievements.value("dizzies") == before["dizzies"] + 1
		and app.achievements.is_unlocked("A_BIT_OF_EVERYTHING")
		and app.achievements.is_unlocked("GENTLE_TOUCH") and app.achievements.is_unlocked("SNACK_TIME") and app.achievements.is_unlocked("SEEING_STARS"),
		"petting, treats and moods count towards their achievements: %s" % [app.achievements.to_dict()])
	_check(app.achievements.value("perches") == perches_before + 1 and app.achievements.is_unlocked("WINDOW_SEAT"),
		"and a mate up on a window gives Window Seat")
	stage.window.free()
	app.library.close_all()
	app.free()


func _test_features_on_the_settings_page() -> void:
	print("Features on the Settings page")
	var pages := []
	var original := BuddyConfig.current()
	for build: BuddyConfig in [original, _build_without(["petting", "feeding", "moods", "break_reminders", "timers"]),
			_build_without(["hide_and_seek", "hide_and_seek_mates", "racing", "fishing"]), _build_without(["stick", "bed", "trampoline"])]:
		BuddyConfig.use(build)
		var settings := AppSettings.new()
		settings.persist = false
		var studio: Node = load("res://tools/buddy_studio.tscn").instantiate()
		studio.set("hosted", true)
		studio.set("settings", settings)
		root.add_child(studio)
		var page: Control = studio.call("tab", "settings")
		var words := PackedStringArray()
		var petting: CheckButton = null
		var cards := {}  # the switches' card titles
		for control: Node in page.find_children("*", "Control", true, false):
			if control is Label or control is Button:
				words.append(control.get("text"))
			if control is CheckButton and control.text == Labels.text("settings.petting"):
				petting = control
			if control is CheckButton:
				cards[control.text] = _card_title(control)
		if petting != null:
			petting.button_pressed = false
		pages.append([words, petting != null and not settings.petting, cards])
		studio.free()
	BuddyConfig.use(original)
	var full: PackedStringArray = pages[0][0]
	var bare: PackedStringArray = pages[1][0]
	var labels := ["settings.interact", "settings.petting", "settings.feeding", "settings.moods", "settings.petting_note",
		"settings.feeding_note", "settings.breaks", "menu.break_reminder", "settings.timers", "settings.timer_focus",
		"settings.timer_break", "settings.timer_note", "settings.timer_breaks_note"]
	var missing := PackedStringArray()
	var left := PackedStringArray()
	for key: String in labels:
		if not full.has(Labels.text(key)):
			missing.append(key)
		if bare.has(Labels.text(key)):
			left.append(key)
	_check(missing.is_empty() and pages[0][1], "the page has the Petting and treats card, the Break reminders card and the Timers card, and its switches work: missing %s" % [missing])
	_check(left.is_empty(), "a build without them has neither card, and no word of them: %s" % [left])
	# The games have a card of their own, with every game's switch on it, and none without them.
	var no_games: PackedStringArray = pages[2][0]
	var cards: Dictionary = pages[0][2]
	var astray := PackedStringArray()
	for key: String in ["settings.hide_and_seek", "settings.hide_and_seek_mates", "settings.racing", "settings.fishing"]:
		if cards.get(Labels.text(key), "") != Labels.text("settings.games"):
			astray.append("%s on %s" % [key, cards.get(Labels.text(key), "no card")])
	var games_left := PackedStringArray()
	for key: String in ["settings.games", "settings.hide_and_seek", "settings.hide_and_seek_mates", "settings.racing",
			"settings.fishing", "settings.hide_and_seek_note", "settings.hide_and_seek_mates_note", "settings.racing_note",
			"settings.fishing_note"]:
		if not full.has(Labels.text(key)):
			astray.append("%s missing" % key)
		if no_games.has(Labels.text(key)):
			games_left.append(key)
	_check(astray.is_empty(), "the Games card has the switch and the note of each game: %s" % [astray])
	_check(games_left.is_empty() and no_games.has(Labels.text("settings.interact")),
		"a build without the games has no Games card, and still has the others: %s" % [games_left])
	# The toys too, on a card of their own.
	var no_toys: PackedStringArray = pages[3][0]
	var toys_astray := PackedStringArray()
	var toys_left := PackedStringArray()
	for key: String in ["settings.stick", "settings.bed", "settings.trampoline"]:
		if cards.get(Labels.text(key), "") != Labels.text("settings.toys"):
			toys_astray.append("%s on %s" % [key, cards.get(Labels.text(key), "no card")])
	for key: String in ["settings.toys", "settings.stick", "settings.bed", "settings.trampoline", "settings.stick_note",
			"settings.bed_note", "settings.trampoline_note"]:
		if not full.has(Labels.text(key)):
			toys_astray.append("%s missing" % key)
		if no_toys.has(Labels.text(key)):
			toys_left.append(key)
	_check(toys_astray.is_empty(), "the Toys card has the switch and the note of each toy: %s" % [toys_astray])
	_check(toys_left.is_empty() and no_toys.has(Labels.text("settings.games")) and no_toys.has(Labels.text("settings.interact")),
		"a build without the toys has no Toys card, and still has the others: %s" % [toys_left])


## The Settings page opened from a mate's menu: its hat and its colours are on the This mate card,
## where the build has them, and picking one there dresses the mate; a change made in the mate's
## menu shows there too.
func _test_looks_on_the_settings_page() -> void:
	print("Hats and colours on the Settings page")
	var original := BuddyConfig.current()
	for build: BuddyConfig in [original, _build_without(["hats", "colours"])]:
		BuddyConfig.use(build)
		var app := _quiet_app()
		var stage := _stage_on_two_screens(app, 600.0)
		app.stages.append(stage)
		var studio: Node = load("res://tools/buddy_studio.tscn").instantiate()
		studio.set("hosted", true)
		studio.set("settings", app.settings)
		studio.set("stage", stage)
		root.add_child(studio)
		var page: Control = studio.call("tab", "settings")
		var hat: OptionButton = page.get("_hat")
		var colour: OptionButton = page.get("_colour")
		if build == original:
			_check(hat != null and colour != null and _card_title(hat) == Labels.text("settings.mate")
				and _card_title(colour) == Labels.text("settings.mate") and hat.item_count == HatArt.HATS.size() + 1
				and colour.item_count == ColourVariants.VARIANTS.size() + 1 and hat.selected == 0 and colour.selected == 0
				and hat.get_item_text(0) == Labels.text("hat.none") and colour.get_item_text(0) == Labels.text("colour.own"),
				"the This mate card has the mate's hat and colours, No hat and Its own colours to start with")
			var crown := HatArt.HATS.find("crown") + 1
			var lilac := ColourVariants.VARIANTS.find("lilac") + 1
			hat.select(crown)
			hat.item_selected.emit(crown)
			colour.select(lilac)
			colour.item_selected.emit(lilac)
			_check(stage.settings.hat == "crown" and stage.view.hat == "crown" and stage.settings.colour == "lilac"
				and stage.view.colour == "lilac", "picking a hat and colours there dresses the mate")
			stage.set_hat("santa")
			stage.set_colour("")
			_check(hat.get_item_text(hat.selected) == Labels.text("hat.santa") and colour.selected == 0,
				"and a hat put on in the mate's menu shows on the page")
		else:
			_check(hat == null and colour == null and not _texts_of(page).has(Labels.text("settings.hat"))
				and not _texts_of(page).has(Labels.text("settings.colour")), "a build without hats and colours has neither row")
		studio.free()
		stage.window.free()
		app.library.close_all()
		app.free()
	BuddyConfig.use(original)


## The text of every label and button on [param page].
func _texts_of(page: Control) -> PackedStringArray:
	var words := PackedStringArray()
	for control: Node in page.find_children("*", "Control", true, false):
		if control is Label or control is Button:
			words.append(control.get("text"))
	return words


## The title of the Settings page's card that holds [param control], or "" if none does.
func _card_title(control: Node) -> String:
	var at := control.get_parent()
	while at != null:
		if at is VBoxContainer and at.get_parent() is PanelContainer and at.get_child_count() > 0 and at.get_child(0) is Label:
			return (at.get_child(0) as Label).text
		at = at.get_parent()
	return ""


func _test_steam() -> void:
	print("Steam (with a stand-in for GodotSteam)")
	var off := SteamService.new()
	_check(not off.start(0) and not off.running and off.status.contains("App ID"), "no App ID, no Steam")
	if SteamService.plugin_present():
		_check_godotsteam_api()
	else:
		_check(not off.start(480) and off.status.contains("GodotSteam"), "no GodotSteam add-on, no Steam, and it says why")
	off.unlock("X")
	off.set_presence("Status_Idle")
	_check(off.workshop_buddies().is_empty(), "everything is safe to call without Steam")
	_check(BuddyConfig.load_all().steam_app_id == 0
		and FileAccess.get_file_as_string(BuddyConfig.PROJECT_FILE).contains("\"steam_app_id\": 0,")
		and FileAccess.get_file_as_string(BuddyConfig.PROJECT_FILE).contains("\"allow_api_keys\": true,"),
		"the project ships with no App ID, written the way the Steam build job looks for it")
	var written_off := PackedStringArray()
	for f in Features.all():
		var key := f.config_key if f.config_key != "" else f.id
		if not FileAccess.get_file_as_string(BuddyConfig.PROJECT_FILE).contains("\"%s\": true," % key):
			written_off.append(key)
	_check(written_off.is_empty(), "every feature is written \"<name>\": true, as STEAM_FEATURES_OFF looks for it: not %s" % [written_off])

	var fake := FakeSteam.new()
	var steam := SteamService.new()
	_check(not steam.start(480, true, fake) and steam.running and fake.app == 480,
		"started with the App ID as the first argument")
	_check(not fake.log.has("restart 480"), "never restarted through Steam from the editor")
	var old := OldSteam.new()
	var older := SteamService.new()
	older.start(480, false, old)
	_check(older.running and old.got == [true, 480, false], "the older start-up call gets its arguments by name")
	old.free()
	older.free()

	fake.stats_arrived = false
	steam.unlock("HELLO_THERE")
	steam.store()
	_check(not fake.achieved.has("HELLO_THERE") and fake.stores == 1, "an achievement waits while Steam's stats are not in yet")
	fake.stats_arrived = true
	steam.store()
	_check(fake.achieved.has("HELLO_THERE"), "and is sent with the next store")
	steam.set_presence("Status_Dancing", {"buddy": "Kori", "move": "Bounce"})
	_check(fake.presence.get("steam_display") == "#Status_Dancing" and fake.presence.get("buddy") == "Kori",
		"rich presence names a token and fills in its words")

	# Achievements and Steam agree.
	fake.achieved["NAP_TIME"] = true
	fake.stats["throws"] = 42
	var a := Achievements.load_all()
	a.sync_with_steam(steam)
	_check(a.value("throws") == 42 and a.is_unlocked("YEET"), "a count Steam has higher is taken from Steam")
	steam.store()  # (the app's next frame would)
	_check(fake.achieved.has("BEST_FRIENDS") and a.is_unlocked("NAP_TIME") and fake.stats.get("pokes") == 500,
		"achievements from this computer go to Steam, ones from Steam come here, and stats go up")
	_check(_shown_on_a_desktop(a).size() == 37 and a.is_unlocked("SHARING_IS_CARING"),
		"on Steam the Workshop achievements are shown, and one already earned is given")

	# Workshop buddies the player subscribed to.
	var ws := SCRATCH.path_join("workshop")
	BuddyImporter._remove_tree(ws)
	var installed := ProjectSettings.globalize_path(ws.path_join("111"))
	DirAccess.make_dir_recursive_absolute(installed)
	BuddyImporter._copy_file("res://characters/_templates/image_pack/sit.png", installed.path_join("idle.png"))
	BuddyImporter.write_manifest(installed, {"name": "Shared Pal"})
	fake.subscribed = [111, 222]
	fake.installed = {111: installed}
	var items := steam.workshop_buddies()
	_check(items.size() == 1 and items[0]["id"] == "workshop-111" and fake.log.has("download 222"),
		"installed Workshop items are listed, and one not yet downloaded is asked for")
	var library := CharacterLibrary.new()
	library.folders = PackedStringArray(["res://characters"])
	library.workshop = items
	library.scan()
	var info := library.find("workshop-111")
	_check(info != null and info.display_name == "Shared Pal" and info.is_workshop() and not info.writable,
		"a Workshop buddy is in the library, read-only")
	_check(library.load_character("workshop-111").id == "workshop-111", "and loads")
	_check(SteamService.is_workshop_id("workshop-111") and not SteamService.is_workshop_id("kori"), "Workshop ids")
	library.close_all()

	# Sharing a buddy: a clean copy without working files, a new item, then the update.
	SteamService.uploads_file = SCRATCH.path_join("workshop_uploads.json")
	DirAccess.remove_absolute(SteamService.uploads_file)
	var mine := ws.path_join("my-pal")
	BuddyImporter._copy_tree("res://characters/_templates/image_pack", mine, null, BuddyImporter.Result.new())
	DirAccess.make_dir_recursive_absolute(mine.path_join("_source"))
	BuddyImporter._write_text(mine.path_join("_source/notes.txt"), "working file")
	var staged := ws.path_join("staged")
	_check(BuddyImporter.stage_for_workshop(mine, staged) == "" and FileAccess.file_exists(staged.path_join("character.json"))
		and DirAccess.dir_exists_absolute(staged.path_join("idle")) and not DirAccess.dir_exists_absolute(staged.path_join("_source")),
		"a buddy is got ready for the Workshop without its working files")
	_check(BuddyImporter.stage_for_workshop("res://characters/remix", staged) != "", "a drawn buddy cannot be shared")
	var preview := ws.path_join("workshop_preview.png")
	_check(load("res://tools/studio/buddies_tab.gd")._make_preview(mine, preview) == "" and FileAccess.file_exists(preview),
		"a preview picture is made")
	var outcome: Array = []
	steam.upload_finished.connect(func(ok: bool, _message: String, file_id: int, agreement: bool) -> void:
		outcome.append([ok, file_id, agreement]))
	_check(steam.upload(mine, staged, "My Pal", "A pal.", SteamService.VISIBILITY_FRIENDS, "", preview, PackedStringArray(["Buddy"])) == "",
		"an upload starts")
	_check(outcome == [[true, 999, true]] and fake.log.has("create 480 0") and fake.log.has("title My Pal")
		and fake.log.has("visibility 1") and fake.log.has("content staged"),
		"a new item is made, filled in and sent; the agreement still has to be accepted: %s" % [outcome])
	_check(SteamService.uploaded_id(mine) == 999 and not steam.uploading(), "the item is remembered for next time")
	fake.log.clear()
	steam.upload(mine, staged, "My Pal", "A pal.", SteamService.VISIBILITY_PUBLIC, "New hat", preview, PackedStringArray())
	_check(not fake.log.has("create 480 0") and fake.log.has("update 999") and fake.log.has("submit New hat"),
		"sharing it again updates the same item")
	_check(steam.upload(mine, staged, " ", "", 0, "", "", PackedStringArray()) != "", "an item needs a title")

	# A feature that waits for a Steam DLC is there only for a player who owns it.
	var was := SteamService.current()
	SteamService.use(steam)
	var dlc_build := BuddyConfig.new()
	dlc_build.apply({"features": {"feeding": "steam_dlc:1234", "moods": "steam_dlc:5678"}})
	fake.dlcs = {1234: true}
	_check(steam.owns_dlc(1234) and not steam.owns_dlc(5678) and not steam.owns_dlc(0),
		"Steam is asked which DLC the player owns")
	_check(Features.in_build("feeding", dlc_build) and not Features.in_build("moods", dlc_build)
		and Features.in_build("petting", dlc_build), "a feature set to \"steam_dlc:<App ID>\" is in the build only with that DLC")
	SteamService.use(off)
	_check(not Features.in_build("feeding", dlc_build), "and never without Steam")
	SteamService.use(was)
	steam.free()
	fake.free()
	off.free()
	SteamService.uploads_file = "user://workshop_uploads.json"
	Achievements.save_path = "user://achievements.json"


func _test_autostart() -> void:
	print("Starting when the user logs in")
	_check(not Autostart.supported() and not Autostart.is_on(), "not offered from the Godot editor")
	var entry := Autostart.desktop_entry("Buddy Pal", PackedStringArray(["/opt/My Games/pal.x86_64", "--x=50%"]))
	_check(entry.contains("Exec=\"/opt/My Games/pal.x86_64\" --x=50%%") and entry.contains("Type=Application"),
		"a Linux desktop entry quotes a path with spaces and doubles a %%: %s" % entry)
	var odd := Autostart.desktop_entry("Pal", PackedStringArray(["/home/me/$HOME/pal"]))
	_check(odd.contains("Exec=\"/home/me/\\\\$HOME/pal\""), "and escapes a $ the way the specification asks")
	var agent := Autostart.launch_agent("com.example.pal", PackedStringArray(["/usr/bin/open", "-a", "/Applications/Pal & Co.app"]))
	_check(agent.contains("<key>RunAtLoad</key>") and agent.contains("<string>/Applications/Pal &amp; Co.app</string>")
		and agent.contains("<string>com.example.pal</string>"), "a macOS launch agent")
	Autostart.home_override = ProjectSettings.globalize_path(SCRATCH)
	_check(Autostart.entry_file().ends_with("/.config/autostart/buddy-studio-desktop.desktop") or OS.get_name() != "Linux",
		"the desktop entry goes in ~/.config/autostart")
	Autostart.home_override = ""
	_check(Autostart.windows_command().begins_with("\"") and Autostart.windows_command().ends_with("\""),
		"the Windows command is the program's path in quotes")


# ---- The desktop around the mates: full-screen games, clicks, power, screen scales -----------

func _test_desktop() -> void:
	print("The desktop: full-screen games, click-through, the frame rate, power")
	# The DesktopWatch extension (addons/desktop_watch) is built for this platform and loads.
	var built := OS.get_name() in ["Linux", "Windows"]
	_check(not built or (ClassDB.class_exists("DesktopWatch") and DesktopInfo.watch() != null
		and str(DesktopInfo.watch().call("version")) != ""), "the DesktopWatch extension loads here")
	if DesktopInfo.watch() != null:
		var answer: Dictionary = DesktopInfo.watch().call("foreground_window")
		_check(answer.has("ok"), "and answers (here: %s, backend %s)" % [answer, DesktopInfo.watch().call("backend")])

	var game := {"ok": true, "window": true, "own": false, "desktop": false, "fullscreen": true,
		"rect": Rect2i(0, 0, 1920, 1080), "screen_rect": Rect2i(0, 0, 1920, 1080)}
	var covered := FullscreenWatch.covered_now(game)
	_check(covered == [Rect2i(0, 0, 1920, 1080)], "a full-screen game covers its screen")
	game["fullscreen"] = false
	_check(FullscreenWatch.covered_now(game).is_empty() and FullscreenWatch.covered_now({"ok": false}).is_empty(),
		"an ordinary window, or no answer, covers nothing")
	_check(FullscreenWatch.in_the_way(Rect2i(1700, 900, 300, 300), covered)
		and not FullscreenWatch.in_the_way(Rect2i(2000, 900, 300, 300), covered),
		"only a mate on the game's screen steps aside")
	DesktopInfo.fake = {"foreground": {"ok": true, "fullscreen": true, "screen_rect": Rect2i(0, 0, 800, 600)}}
	var watch := FullscreenWatch.new()
	var heard: Array = []
	watch.changed.connect(func(areas: Array[Rect2i]) -> void: heard.append(areas.size()))
	watch.check()
	watch.check()
	DesktopInfo.fake = {"foreground": {"ok": true, "fullscreen": false}}
	watch.check()
	_check(heard == [1, 0] and FullscreenWatch.supported(), "the watch says when it changes, and only then")
	watch.free()
	DesktopInfo.fake = {}

	# Click-through on Windows: a hole around the pointer, inside the window, and nothing else.
	var hole := MateStage.keyhole(Vector2i(200, 300), Rect2i(50, 60, 40, 40))
	_check(hole.size() == 11 and hole[0] == Vector2.ZERO and hole[2] == Vector2(200, 300)
		and hole.has(Vector2(50, 60)) and hole.has(Vector2(90, 100)) and hole[hole.size() - 1] == Vector2(0, 60),
		"a keyhole: the window's outline, a cut in, round the hole and back out")
	_check(_even_odd(hole, Vector2(70, 80)) == false and _even_odd(hole, Vector2(10, 10)) and _even_odd(hole, Vector2(150, 250)),
		"by the even-odd rule the hole is left out and the rest is kept")
	_check(MateStage.keyhole(Vector2i(200, 300), Rect2i(-100, -100, 40, 40)).is_empty(),
		"a hole wholly outside the window leaves all of it")
	_check(MateStage.keyhole(Vector2i(200, 300), Rect2i(-10, 20, 40, 40))[5] == Vector2(1, 20),
		"a hole at the edge is kept a pixel inside")
	_check(MateStage.rect_polygon(Rect2i(1, 2, 3, 4)) == PackedVector2Array([Vector2(1, 2), Vector2(4, 2), Vector2(4, 6), Vector2(1, 6)]),
		"the mate's rectangle as a polygon")

	# Double-clicks are told by where the presses land on the screen, not in the window (which
	# slides along with a dancing mate).
	var clicks := MateStage.new()
	var first := clicks._second_press(Vector2(500, 400), 1000)
	_check(not first and clicks._second_press(Vector2(503, 402), 1190), "a second press soon after, in the same place, is a double-click")
	clicks._second_press(Vector2(500, 400), 5000)
	_check(not clicks._second_press(Vector2(500, 400), 5000 + MateStage.DOUBLE_CLICK_MS + 1), "one that comes too late is not")
	clicks._second_press(Vector2(500, 400), 9000)
	_check(not clicks._second_press(Vector2(520, 400), 9100), "nor one somewhere else on the screen")
	clicks.free()

	# The frame-rate governor.
	var cases := [
		[60, false, 2, false, 60], [60, false, 1, false, 30], [60, false, 0, false, 15], [60, false, -1, false, 5],
		[30, false, 1, false, 30], [30, false, 0, false, 15], [0, false, 2, false, 0], [0, false, 1, false, 30],
		[60, true, 0, false, 60], [0, true, -1, false, 0], [60, false, 2, true, 30], [0, false, 2, true, 30],
		[60, false, 0, true, 15],
	]
	var wrong := PackedStringArray()
	for c: Array in cases:
		var got := BuddyDesktopApp.choose_frame_rate(c[0], c[1], c[2], c[3])
		if got != c[4]:
			wrong.append("%s -> %d" % [c, got])
	_check(wrong.is_empty(), "the frame rate follows what is on screen: %s" % [wrong])

	# Power: Linux's /sys/class/power_supply and macOS's pmset.
	var sys := SCRATCH.path_join("power_supply")
	BuddyImporter._remove_tree(sys)
	BuddyImporter._write_text(sys.path_join("BAT0/type"), "Battery\n")
	BuddyImporter._write_text(sys.path_join("AC/type"), "Mains\n")
	BuddyImporter._write_text(sys.path_join("AC/online"), "0\n")
	_check(DesktopInfo.power_from_sysfs(sys) == 1, "a laptop unplugged is on battery")
	BuddyImporter._write_text(sys.path_join("AC/online"), "1\n")
	_check(DesktopInfo.power_from_sysfs(sys) == 0, "plugged in, on mains")
	_check(DesktopInfo.power_from_sysfs(SCRATCH.path_join("nothing")) == -1, "no answer where there is nothing to read")
	_check(DesktopInfo.power_from_pmset("Now drawing from 'Battery Power'\n -InternalBattery-0") == 1
		and DesktopInfo.power_from_pmset("Now drawing from 'AC Power'") == 0, "macOS's pmset is understood")
	BuddyImporter._remove_tree(sys)

	# The settings that go with it.
	AppSettings.file_path = SCRATCH.path_join("desktop_settings.json")
	var s := AppSettings.new()
	_check(not s.ghost and s.pause_for_fullscreen and s.battery_saver and s.ui_scale == 0.0,
		"ghost mode off, the full-screen pause and battery saver on, the interface like the screen")
	s.ghost = true
	s.ui_scale = 1.5
	s.save(true)
	var back := AppSettings.load_from_disk()
	_check(back.ghost and back.ui_scale == 1.5, "and they are saved")
	BuddyConfig.write_json(AppSettings.file_path, {"ui_scale": 3.3})
	_check(AppSettings.load_from_disk().ui_scale == 0.0, "an interface size that is not offered is ignored")
	AppSettings.file_path = "user://settings.json"


## True if [param point] is inside [param polygon] by the even-odd rule (as Windows fills it).
func _even_odd(polygon: PackedVector2Array, point: Vector2) -> bool:
	var inside := false
	var j := polygon.size() - 1
	for i in range(polygon.size()):
		var a := polygon[i]
		var b := polygon[j]
		if (a.y > point.y) != (b.y > point.y) and point.x < (b.x - a.x) * (point.y - a.y) / (b.y - a.y) + a.x:
			inside = not inside
		j = i
	return inside


func _test_screen_scale() -> void:
	print("Screen scales")
	_check(Platform.screen_scale(0) >= 1.0, "a screen's scale is at least 1")
	Platform.interface_scale = 1.5
	_check(is_equal_approx(Platform.ui_scale_on(0), 1.5), "an interface size chosen on the Settings page wins")
	var window := Window.new()
	window.min_size = Vector2i(400, 300)
	root.add_child(window)
	var scale := StudioUI.ScaleFollower.attach(window, 0)
	_check(is_equal_approx(scale, 1.5) and is_equal_approx(window.content_scale_factor, 1.5) and window.min_size == Vector2i(600, 450),
		"a Studio window is drawn at that size, and its smallest size grows with it")
	Platform.interface_scale = 2.0
	StudioUI.ScaleFollower.attach(window, 0)
	_check(window.min_size == Vector2i(800, 600) and window.get_meta("scale_follower") is StudioUI.ScaleFollower,
		"changing the size again rescales from the size in points, with the same follower")
	window.queue_free()
	Platform.interface_scale = 0.0
	DesktopInfo.fake = {"scale": 1.25}
	_check(DesktopInfo.desktop_scale() == 1.25, "the desktop's own scale is read (X11's Xft.dpi)")
	DesktopInfo.fake = {}


func _test_redraws() -> void:
	print("Performance: a mate is only drawn when it would look different")
	var o := CommandLine.parse(PackedStringArray(["--dance", "--nap", "--character", "kori"]))
	_check(o.dance and o.nap and o.character == "kori" and not o.is_batch(), "--dance and --nap start the mates dancing or asleep")
	_check(CommandLine.parse(PackedStringArray(["--hide-and-seek"])).hide_and_seek and not o.hide_and_seek,
		"--hide-and-seek starts a game of hide and seek")
	_check(CommandLine.parse(PackedStringArray(["--race"])).race and not o.race, "--race starts a race")
	var library := CharacterLibrary.new()
	library.scan()

	# Which picture of a picture character shows: its key changes with each picture of the clip.
	var kori: SpriteCharacter = SpritePackLoader.load_pack("kori", "res://characters/kori")
	var idle := kori.get_clip("idle").frames(true)
	var frame := CharacterFrame.new()
	frame.clip = "idle"
	var changes := 0
	var last := kori.picture_key(frame)
	var sequence_right := true
	for i in range(300):
		frame.clip_time = i / 30.0
		var key := kori.picture_key(frame)
		if key != last:
			changes += 1
		last = key
		sequence_right = sequence_right and idle.frame_at(frame.clip_time) == idle.frame_at(idle.ends[idle.frame_index(frame.clip_time)] - 0.001)
	_check(changes >= 50 and changes <= 83, "a picture character's key changes with each picture of its clip (%d times in Kori's 10 s idle)" % changes)
	_check(sequence_right and idle.frame_index(0.0) == 0 and idle.frame_index(idle.duration() + 0.001) == 0,
		"frame_index agrees with the frame drawn, and a looping clip starts again")
	frame.clip_time = 0.0
	var idle_key := kori.picture_key(frame)
	frame.clip = "sit"
	var standing_in := kori.picture_key(frame)
	kori.get_clip("sit").frames(true)
	var sitting := kori.picture_key(frame)
	_check(sitting != idle_key and (standing_in == idle_key or standing_in == sitting),
		"another clip is another picture, and the idle picture standing in for it until it is loaded is the idle one")
	kori.close()
	var remix := library.load_character("remix")
	frame.time = 1.0
	var tick := remix.picture_key(frame)
	frame.time = 1.04
	var same := remix.picture_key(frame)
	frame.time = 1.16
	_check(remix is DrawnCharacter and tick == same and remix.picture_key(frame) != tick,
		"a drawn character ticks %.1f times a second for its own little animations" % (remix as DrawnCharacter).ticks_per_second(frame))

	# Drift: half a pixel in all, or one part moving half a pixel.
	var a := MatePicture.new()
	a.whole = PackedFloat32Array([10.0, 20.0])
	a.parts = PackedFloat32Array([1.0, 1.0])
	var b := MatePicture.new()
	b.whole = PackedFloat32Array([10.2, 20.1])
	b.parts = PackedFloat32Array([1.1, 0.9])
	_check(not a.looks_different(b) and is_equal_approx(a.drift_to(b), 0.4), "a few tenths of a pixel are not drawn again")
	b.parts[1] = 1.3
	_check(a.looks_different(b), "half a pixel is")
	b.parts = PackedFloat32Array([1.0, 1.0])
	b.whole = PackedFloat32Array([10.0, 20.0])
	b.key = PackedInt64Array([1])
	_check(a.looks_different(b), "so is any change in steps (another picture, the face, the size...)")
	b.key = a.key
	b.lively = true
	_check(a.looks_different(b) and b.looks_different(a), "and anything lively, every frame, and the frame after it stops")

	# A mate standing about, as the stage sees it 30 times a second.
	var clock := BeatClock.new()
	var settings := AppSettings.new()
	settings.persist = false
	settings.wander = false
	settings.auto_dance = false
	for id in ["kori", "lark", "remix"]:
		var character := library.load_character(id)
		var rng := RandomNumberGenerator.new()
		rng.seed = 7
		var brain := MateBrain.new(clock, Conductor.new(clock), settings, character, rng)
		brain.height = 150.0
		brain.left_x = 0.0
		brain.right_x = 1600.0
		brain.floor_y = 900.0
		brain.place(800.3, 900.0)
		var view := MateView.new()
		view.brain = brain
		view.use_character(character)
		view.character_height = 150.0
		view.origin = Vector2(672.0, 615.0)
		view.whole_pixels = true
		var shown: MatePicture = null
		var redraws := 0
		# What the window shows, worked out the way the drawing works it out (not from
		# MatePicture): the corners of the character's box and, for a picture character, the
		# very texture drawn. A frame that is not drawn again must not differ in either.
		var shown_corners := PackedVector2Array()
		var shown_texture: Texture2D = null
		var worst_drift := 0.0
		var texture_missed := 0
		for i in range(600):
			brain.update(1.0 / 30.0)
			var next := view.picture()
			var corners := _drawn_corners(view)
			var texture := _drawn_texture(view)
			if shown == null or shown.looks_different(next):
				shown = next
				shown_corners = corners
				shown_texture = texture
				redraws += 1
			else:
				worst_drift = maxf(worst_drift, _farthest(shown_corners, corners))
				if texture != shown_texture:
					texture_missed += 1
		_check(redraws < 400 and redraws > 20,
			"%s standing about for 20 s is drawn %d times in 600 frames" % [character.display_name, redraws])
		_check(worst_drift < 1.0 and texture_missed == 0,
			"and between times its outline never moves a whole pixel (at most %.2f) and its picture never changes (%d times)" % [worst_drift, texture_missed])
		_check(view.feet_in_window() == Vector2(128.0, 285.0), "its feet are drawn on a whole pixel of the window (%s)" % view.feet_in_window())
		brain.poke()
		brain.update(1.0 / 30.0)
		_check(view.picture().lively, "a poke's hearts are drawn on every frame")
		brain.start_random_dance(1)
		brain.update(1.0 / 30.0)
		_check(view.picture().lively, "and so is dancing")
		view.free()

	# Every change to a pose that moves the drawing by a pixel or more is drawn.
	for id in ["kori", "remix"]:
		var mistakes := _picture_mistakes(library.load_character(id), clock, settings)
		_check(mistakes.is_empty(), "every part of %s's pose that moves the drawing a pixel makes it drawn again%s" % [id,
			"" if mistakes.is_empty() else " (wrong: %s)" % ", ".join(mistakes)])

	# Clips are made on background threads, several at once: each still gets a serial of its own.
	var serials: Array[int] = []
	var serials_lock := Mutex.new()
	var make_clips := func(_index: int) -> void:
		var mine: Array[int] = []
		for i in range(200):
			mine.append(SpriteClip.create([] as Array[Image], Vector2i.ONE).serial)
		serials_lock.lock()
		serials.append_array(mine)
		serials_lock.unlock()
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(make_clips, 8))
	var distinct := {}
	for serial in serials:
		distinct[serial] = true
	_check(serials.size() == 1600 and distinct.size() == 1600,
		"clips made on 8 threads at once all get serials of their own (%d of %d)" % [distinct.size(), serials.size()])
	# That race hardly ever shows, so check the lock itself: while it is held, a clip being made on
	# another thread waits for it, and then gets a serial no clip had before.
	var last_serial := SpriteClip.create([] as Array[Image], Vector2i.ONE).serial
	var made := [0]
	SpriteClip._count_lock.lock()
	var task := WorkerThreadPool.add_task(func() -> void:
		made[0] = SpriteClip.create([] as Array[Image], Vector2i.ONE).serial)
	OS.delay_msec(100)
	var waited := not WorkerThreadPool.is_task_completed(task)
	SpriteClip._count_lock.unlock()
	WorkerThreadPool.wait_for_task_completion(task)
	_check(waited and made[0] > last_serial,
		"a clip made on another thread waits while the serial count is in use, then gets a new serial")

	# Sleeping: the slow Zs alone do not wake the frame-rate governor; anything else does.
	var particles := ParticleSystem.new()
	var z := Particle.new()
	z.kind = Particle.Kind.ZZZ
	particles.add(z)
	var heart := Particle.new()
	heart.kind = Particle.Kind.HEART
	_check(not particles.any_quick(), "a sleeping mate's Zs are slow")
	particles.add(heart)
	_check(particles.any_quick(), "hearts are quick")
	library.close_all()


## The corners of the box the character is drawn in, in the window's pixels, worked out the way
## [method MateRenderer.draw_character] places the drawing (not from [MatePicture]).
func _drawn_corners(view: MateView) -> PackedVector2Array:
	var brain := view.brain
	var h := view.character_height
	var feet := view.feet_in_window()
	var flip := -1.0 if brain.facing * view.character.natural_facing < 0 else 1.0
	var xform := Transform2D(0.0, Vector2(feet.x, feet.y - brain.body.y * h)) * MateRenderer.body_transform(brain.body, h, flip)
	var half := 0.5 * view.character.aspect_ratio * h
	return PackedVector2Array([xform * Vector2(-half, 0.0), xform * Vector2(half, 0.0),
		xform * Vector2(-half, -h), xform * Vector2(half, -h)])


## The texture a picture character would draw now (null for a character drawn in code).
func _drawn_texture(view: MateView) -> Texture2D:
	if not view.character is SpriteCharacter:
		return null
	var frame := view.current_frame()
	var clip := (view.character as SpriteCharacter)._clip_for(frame.clip)
	return clip.frame_at(frame.clip_time) if clip != null else null


## How far the corner that moved most moved between [param a] and [param b], in pixels.
func _farthest(a: PackedVector2Array, b: PackedVector2Array) -> float:
	var most := 0.0
	for i in range(mini(a.size(), b.size())):
		most = maxf(most, a[i].distance_to(b[i]))
	return most


## Changes each part of a resting mate's pose in turn, by an amount that moves some part of
## [param character]'s drawing (150 pixels tall) by a pixel or more, and returns what
## [MatePicture] gets wrong: a change that is drawn but not noticed (the window would go on
## showing the old picture), or a change to something the character does not draw that is
## (drawn again for nothing). Empty when all is well. Every field of [BodyPose], [LimbPose] and
## [CharacterFrame] has to be listed here, so a field added later is reported until it is; and
## each step of the body is measured on the drawing's own outline, so it cannot be too small.
func _picture_mistakes(character: CharacterBase, clock: BeatClock, settings: AppSettings) -> PackedStringArray:
	var mistakes := PackedStringArray()
	var brain := MateBrain.new(clock, Conductor.new(clock), settings, character, RandomNumberGenerator.new())
	brain.height = 150.0
	brain.place(400.0, 600.0)
	var view := MateView.new()
	view.brain = brain
	view.use_character(character)
	view.character_height = 150.0
	view.whole_pixels = true
	# A resting pose in which every part has room to move (turned a little, so turning shows).
	var body := BodyPose.new()
	body.turn = 30.0
	brain.body = body
	brain.limbs = LimbPose.rest()
	var resting := view.picture()
	var outline := _drawn_corners(view)

	# The whole body: every character draws these.
	var body_steps := {"y": 0.01, "lean": 1.0, "spin": 1.0, "turn": 3.0, "scale_x": 0.03, "scale_y": 0.01, "skew": 0.01}
	for field: String in body_steps:
		var changed := body.copy()
		changed.set(field, float(changed.get(field)) + float(body_steps[field]))
		brain.body = changed
		var moved := _farthest(outline, _drawn_corners(view))
		if moved < 1.0:
			mistakes.append("body.%s (this test's step moves the drawing only %.2f px)" % [field, moved])
		elif not resting.looks_different(view.picture()):
			mistakes.append("body.%s" % field)
		brain.body = body
	# body.x is the sideways step of a move, which moves the feet; body.facing is passed on to
	# brain.facing, which is what the drawing is turned by.
	brain.foot_x += 1.0
	if not resting.looks_different(view.picture()):
		mistakes.append("body.x (the feet a pixel along)")
	brain.foot_x -= 1.0
	brain.facing = -brain.facing
	if not resting.looks_different(view.picture()):
		mistakes.append("body.facing (turned round)")
	brain.facing = -brain.facing

	# Arms, legs, head and face (degrees, or shares of the height, that move a hand, a foot, the
	# head or the eyes a pixel or more): only a character drawn in code draws them.
	var limb_steps := {"arm_l": 2.0, "arm_r": 2.0, "elbow_l": 3.0, "elbow_r": 3.0, "leg_l": 2.0, "leg_r": 2.0,
		"lift_l": 0.05, "lift_r": 0.05, "crouch": 0.05, "head_tilt": 2.0, "head_bob": 0.008,
		"look_x": 0.25, "look_y": 0.25, "eye_open": -0.15, "face": 1}
	for field: String in limb_steps:
		var limbs := LimbPose.rest()
		limbs.set(field, limbs.get(field) + limb_steps[field])
		brain.limbs = limbs
		if resting.looks_different(view.picture()) != character.is_rigged:
			mistakes.append("limbs.%s%s" % [field, "" if character.is_rigged else " (drawn again for nothing)"])
		brain.limbs = LimbPose.rest()

	# The rest of what the character is told (CharacterFrame), each with whether it shows.
	var sprite := character as SpriteCharacter
	var next_picture := 0.5
	if sprite != null:
		next_picture = sprite.get_clip("idle").frames(true).ends[0] + 0.001
		sprite.get_clip("sit").frames(true)
	var drawn := character as DrawnCharacter
	var tick := 1.0 / drawn.ticks_per_second(view.current_frame()) if drawn != null else 0.1
	var frame_changes := {
		# The next picture of the clip, and another clip: only picture characters have clips.
		"clip_time": [func() -> void: brain.clip_time = next_picture, sprite != null],
		"clip": [func() -> void: brain._clip = "sit", sprite != null],
		# A tick later: a drawn character's own little animations move on.
		"time": [func() -> void: brain.time += tick, character is DrawnCharacter],
		# Another size is another picture.
		"height": [func() -> void: view.character_height += 1.0, true],
		# Loose parts swinging out: drawn by characters drawn in code.
		"trail": [func() -> void: brain.trail += 3.0, character.is_rigged],
		# Dancing lights everything up (drawn every frame); the beat only shows while dancing.
		"energy": [func() -> void: brain.energy = 0.5, true],
		"beat": [func() -> void: brain.beat += 0.5, false],
		# Another colour variant is another picture (MateView.set_look).
		"colour": [func() -> void: view.set_look("", "mint"), true],
	}
	for field: String in frame_changes:
		var change: Array = frame_changes[field]
		(change[0] as Callable).call()
		if resting.looks_different(view.picture()) != bool(change[1]):
			mistakes.append("frame.%s%s" % [field, " (drawn again for nothing)" if not change[1] else ""])
		brain.clip_time = 0.0
		brain._clip = "idle"
		view.character_height = 150.0
		brain.time = 0.0
		brain.trail = 0.0
		brain.energy = 0.0
		brain.beat = 0.0
		view.set_look("", "")

	for listed: Array in [[BodyPose.new(), body_steps.keys() + ["x", "facing"]], [LimbPose.new(), limb_steps.keys()],
			[CharacterFrame.new(), frame_changes.keys() + ["limbs"]]]:
		for property in (listed[0] as Object).get_property_list():
			if property.usage & PROPERTY_USAGE_SCRIPT_VARIABLE and not (listed[1] as Array).has(property.name):
				mistakes.append("%s (not in this test)" % property.name)
	view.free()
	return mistakes


## A mate's stage, inside a room (as on a phone or with --inside: no window of its own to move),
## going through frames as the app would: drawn only when it changes, and the frame-rate
## governor told how busy it is.
func _test_resting_stage() -> void:
	print("Performance: a resting stage")
	var app := BuddyDesktopApp.new()
	app.library.scan()
	app.conductor = Conductor.new(app.clock)
	app.settings.persist = false
	app.settings.wander = false
	app.settings.auto_dance = false
	app.settings.auto_actions = false
	app.room = MateRoom.new()
	app.achievements = Achievements.new()  # (an empty list, kept nowhere)
	app.achievements.persist = false
	var window := Window.new()
	var stage := MateStage.new()
	stage.setup(app, window, MateSettings.new("kori"))
	stage._update_world()
	stage.brain.place(200.0, stage.brain.floor_y)
	for i in range(300):
		stage._process(1.0 / 30.0)
	_check(stage.frame_count == 300 and stage.redraw_count > 10 and stage.redraw_count < 200,
		"standing about for 10 s, Kori is drawn %d times in %d frames" % [stage.redraw_count, stage.frame_count])
	_check(stage.activity() == 1, "the governor hears a resting mate")
	var before := stage.redraw_count
	stage.redraw()
	stage._process(1.0 / 30.0)
	_check(stage.redraw_count == before + 1, "a redraw can be asked for (after a pause, a new size...)")
	stage.start_nap()
	for i in range(90):
		stage._process(1.0 / 30.0)
	_check(stage.brain.state == MateBrain.State.SLEEP and not stage.brain.particles.items.is_empty() and stage.activity() == 0,
		"--nap: asleep, Zs floating up, and the governor lets it sleep at the slow rate")
	for i in range(30 * 70):
		stage._process(1.0 / 30.0)
	_check(stage.brain.state == MateBrain.State.SLEEP, "and it sleeps on until it is clicked")
	_check(BuddyDesktopApp.choose_frame_rate(60, false, stage.activity(), false) == 15, "15 frames a second for it")
	before = stage.redraw_count
	stage.brain.poke()
	for i in range(15):
		stage._process(1.0 / 30.0)
	_check(stage.brain.state != MateBrain.State.SLEEP and stage.activity() == 2 and stage.redraw_count == before + 15,
		"a click wakes it, and its hearts are drawn on every frame at the full rate")
	stage.free()
	window.free()
	app.room.free()
	app.library.close_all()  # (its buddies' background work is called off and waited for)
	app.free()


## A mate's stage on a pretend desktop of two screens side by side, each 1920 pixels wide: the
## left one with a taskbar along its bottom (usable down to y = 1040), the right one without
## (usable down to 1080). It counts how often the usable area is asked for, and the tests move
## the pointer and hold the button down. (Godot without a screen has no screens at all.)
class TwoScreenStage extends MateStage:
	## Times the usable area was asked for.
	var area_lookups := 0
	## Where the pretend pointer is, in screen pixels.
	var pointer_at := Vector2.ZERO
	## The pretend mouse buttons held down.
	var buttons := 0

	func _usable_area() -> Rect2i:
		area_lookups += 1
		# (The real one asks about the screen the mate was last seen on, by the same probe.)
		return Rect2i(1920, 0, 1920, 1080) if brain.foot_x >= 1920.0 else Rect2i(0, 0, 1920, 1040)

	func _pointer() -> Vector2:
		return pointer_at

	func _screen_pointer(_max_age: float) -> Vector2i:
		return Vector2i(pointer_at.round())

	func _buttons_held() -> int:
		return buttons


## An app with its settings, characters and achievements, as the stages need, kept nowhere.
func _quiet_app() -> BuddyDesktopApp:
	var app := BuddyDesktopApp.new()
	app.library.scan()
	app.conductor = Conductor.new(app.clock)
	app.settings.persist = false
	app.settings.wander = false
	app.settings.auto_dance = false
	app.achievements = Achievements.new()
	app.achievements.persist = false
	return app


## A Kori on [param app]'s pretend two-screen desktop, in a window of its own, standing at
## [param x] on the floor of its screen.
func _stage_on_two_screens(app: BuddyDesktopApp, x: float) -> TwoScreenStage:
	var window := Window.new()
	var stage := TwoScreenStage.new()
	window.add_child(stage)
	stage.setup(app, window, MateSettings.new("kori"))
	stage.place_on_screen(0.5)
	stage.brain.place(x, stage.brain.floor_y)
	stage.brain.wake()  # (standing, not falling in from above)
	for i in range(10):
		stage._process(1.0 / 60.0)
	return stage


## Carries [param stage]'s mate to the right, 40 pixels a frame (and up a little with
## [param in_air]), and lets go of it [param late] frames after it crosses onto the right-hand
## screen.
func _carry_across(stage: TwoScreenStage, late: int, in_air: bool) -> void:
	stage.pointer_at = Vector2(stage.brain.foot_x, stage.brain.foot_y - 60.0)
	stage.buttons = MOUSE_BUTTON_MASK_LEFT
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	stage._unhandled_input(press)
	var after := -1
	while after < late:
		stage.pointer_at += Vector2(40.0, -12.0 if in_air else 0.0)
		stage._process(1.0 / 60.0)
		if after >= 0 or stage.brain.foot_x >= 1920.0:
			after += 1
	stage.buttons = 0
	var release := InputEventMouseButton.new()
	release.button_index = MOUSE_BUTTON_LEFT
	release.pressed = false
	stage._unhandled_input(release)


## A mate in a window of its own on the desktop (not inside a room): drawn on whole pixels, only
## when it changes, by having its own window drawn and shown once; the screen looked up now and
## then; and a mate carried onto another screen landing there.
func _test_desktop_stage() -> void:
	print("Performance: a mate in its own window on the desktop")
	var app := _quiet_app()
	var stage := _stage_on_two_screens(app, 800.3)
	var window := stage.window
	var view := stage.view
	_check(not stage.inside and view.whole_pixels and view.feet_in_window() == view.feet_in_window().round()
			and Vector2(window.position) == view.origin,
		"the window sits on a whole pixel, and the feet on a whole pixel of it (%s at %s)" % [view.feet_in_window(), window.position])

	# Each redraw has this window, and only this window, drawn and shown once.
	var rid := window.get_viewport_rid()
	RenderingServer.viewport_set_update_mode(rid, RenderingServer.VIEWPORT_UPDATE_DISABLED)
	stage.redraw()
	stage._process(1.0 / 60.0)
	_check(RenderingServer.viewport_get_update_mode(rid) == RenderingServer.VIEWPORT_UPDATE_ONCE,
		"a mate drawn again has its own window drawn and shown once")
	var still := 0
	for i in range(30):
		RenderingServer.viewport_set_update_mode(rid, RenderingServer.VIEWPORT_UPDATE_DISABLED)
		var before := stage.redraw_count
		stage._process(1.0 / 60.0)
		if stage.redraw_count == before and RenderingServer.viewport_get_update_mode(rid) == RenderingServer.VIEWPORT_UPDATE_DISABLED:
			still += 1
	_check(still > 0, "and a frame in which it does not change leaves the window alone (%d of 30)" % still)

	# The screen's usable area is asked for once a second while the mate rests.
	stage.area_lookups = 0
	for i in range(180):
		stage._process(1.0 / 60.0)
	_check(stage.area_lookups >= 2 and stage.area_lookups <= 4,
		"resting for 3 s, the usable area is looked up %d times (about once a second)" % stage.area_lookups)

	# Walking: the window moves along by whole pixels, the feet stay on the same pixel of it, and
	# the mate is drawn again only for the walking clip's next picture.
	(stage.character as SpriteCharacter).get_clip("walk").frames(true)  # (decoded now, not in the background)
	stage.brain.walk_to(stage.brain.foot_x + 400.0)
	for i in range(30):
		stage._process(1.0 / 60.0)  # (past the blend into walking)
	var feet := view.feet_in_window()
	var start_x := window.position.x
	var feet_kept := true
	var redraws := 0
	var new_pictures := 0
	var drawn_for_nothing := 0
	var last_key := stage.character.picture_key(view.current_frame())
	for i in range(60):
		var before := stage.redraw_count
		stage._process(1.0 / 60.0)
		var key := stage.character.picture_key(view.current_frame())
		var drawn := stage.redraw_count > before
		redraws += 1 if drawn else 0
		new_pictures += 1 if key != last_key else 0
		drawn_for_nothing += 1 if drawn and key == last_key else 0
		last_key = key
		feet_kept = feet_kept and view.feet_in_window() == feet
	_check(stage.brain.state == MateBrain.State.WALK and window.position.x - start_x >= 40 and feet_kept,
		"walking, the window moves %d pixels and the feet stay on the same pixel of it" % (window.position.x - start_x))
	_check(new_pictures > 3 and redraws == new_pictures and drawn_for_nothing == 0,
		"and it is drawn %d times in 60 frames, once for each new picture of the walk (%d)" % [redraws, new_pictures])
	window.free()

	# Carried onto the other screen and let go of at once, or a frame or two later: it lands on
	# that screen (and on its floor), not back on the edge of the one it was picked up on.
	var landed := 0
	var tries := 0
	for in_air in [false, true]:
		for late in range(3):
			var carried := _stage_on_two_screens(app, 1700.0)
			_carry_across(carried, late, in_air)
			for i in range(120):
				carried._process(1.0 / 60.0)
			tries += 1
			var right_floor := 1080.0 - roundf(0.04 * carried.brain.height)
			if carried.brain.foot_x >= 1920.0 and carried.brain.on_floor() and is_equal_approx(carried.brain.foot_y, right_floor):
				landed += 1
			else:
				print("        let go %d frames after crossing%s: x %.0f, y %.0f, %s" % [late, " in the air" if in_air else "",
					carried.brain.foot_x, carried.brain.foot_y, MateBrain.State.keys()[carried.brain.state]])
			carried.window.free()
	_check(landed == tries, "carried onto the next screen and let go, it lands there, on its floor (%d of %d)" % [landed, tries])
	app.library.close_all()  # (its buddies' background work is called off and waited for)
	app.free()


## Mates stepped aside for a full-screen game ([method MateStage.set_paused]): the app goes by where
## each would be shown, from its brain and its size ([method MateStage.screen_rect]), not by its
## window, which is out of sight meanwhile. Called back, or made smaller, while it is aside, a mate
## comes back once it is clear of the game; one called back into the game's way steps aside at once;
## and the window of one that stays aside is left where it is. (These mates have windows of their
## own, which set_paused hides. The app's main window, which it moves off the screen where it cannot
## be minimised, is in the desktop tour: _aside_for_games in tests/desktop/desktop_tour.gd.)
func _test_aside_for_games() -> void:
	print("Mates aside for a full-screen game")
	var app := _quiet_app()
	app.settings.changed.connect(app.apply_settings)  # (as BuddyDesktopApp._watch_settings has it)
	app.settings.pause_for_fullscreen = true
	app.fullscreen = FullscreenWatch.new()
	var first := _stage_on_two_screens(app, 1500.0)
	var second := _stage_on_two_screens(app, 400.0)
	app.stages.append_array([first, second])
	var left := Rect2i(0, 0, 960, 1080)
	var right := Rect2i(960, 0, 960, 1080)

	# A game on the right half of the left-hand screen, where the first mate is. Called back, the mates
	# are dropped in a third and two thirds of the way across: the first clear of the game, the second
	# in its way.
	app.fullscreen.covered = [right]
	app._apply_fullscreen()
	var first_aside := first.paused and not second.paused
	app.call_mates_back()
	_check(first_aside and not first.paused and first.window.visible and not right.intersects(first.screen_rect()),
		"called back while aside for a game, a mate dropped in clear of it comes back at once (at %d; aside %s, shown %s)"
		% [first.brain.foot_x, first.paused, first.window.visible])
	_check(second.paused and not second.window.visible,
		"and one dropped into the game's way steps aside at once (at %d)" % second.brain.foot_x)

	# A game on the left half instead, with the first mate standing there: it steps aside, and its window
	# is moved off the screen, as the main window's is where it cannot be minimised (by hand: this one
	# is hidden). Called back, it is dropped in further along (a third of the way across), still in the
	# game's way: it stays aside, and its window is left where it is, to be put where the mate is as
	# the mate comes back.
	first.brain.place(300.0, first.brain.floor_y)
	first.brain.wake()
	for i in range(5):
		first._process(1.0 / 60.0)
	app.fullscreen.covered = [left]
	app._apply_fullscreen()
	first.window.position = Vector2i(-20000, -20000)
	app.call_mates_back()
	_check(first.paused and first.window.position == Vector2i(-20000, -20000) and is_equal_approx(first.brain.foot_x, 640.0)
		and left.intersects(first.screen_rect()) and not second.paused,
		"called back into the game's way, it stays aside, and its window is left off the screen (%s)" % first.window.position)

	# Twice its size, standing where its window reaches 10 pixels into the game, it steps aside. Made its
	# own size again meanwhile (Size in its menu: saved, and the settings passed on), it would be clear
	# of the game, and it comes back.
	app.fullscreen.covered = []
	app._apply_fullscreen()
	first.set_scale(2.0)
	first.brain.place(960.0 + first.window.size.x / 2.0 - 10.0, first.brain.floor_y)
	first.brain.wake()
	for i in range(5):
		first._process(1.0 / 60.0)
	var big := first.screen_rect()
	app.fullscreen.covered = [left]
	app._apply_fullscreen()
	var big_aside := first.paused and left.intersects(big)
	first.set_scale(1.0)
	_check(big_aside and not first.paused and not left.intersects(first.screen_rect()),
		"twice its size it steps aside (its window %s), and made its own size again it comes back (%s; aside %s)"
		% [big, first.screen_rect(), first.paused])

	# Showing, just clear of the game, it is made twice its size (Size in its menu), and then given a hat
	# with a brim: each time its window reaches into the game, and it steps aside at once. Its window
	# has its new size by then, but moves to keep the feet where they were only on the next frame: the
	# app goes by where it is going (MateStage.screen_rect), not where it was.
	var grown := {}
	for change: String in ["size", "hat"]:
		first.set_scale(1.0)
		first.set_hat("")
		app.fullscreen.covered = []
		app._apply_fullscreen()
		first.brain.place(960.0 + first.window.size.x / 2.0 + 10.0, first.brain.floor_y)
		first.brain.wake()
		for i in range(5):
			first._process(1.0 / 60.0)
		app.fullscreen.covered = [left]
		app._apply_fullscreen()
		var clear := not first.paused
		if change == "size":
			first.set_scale(2.0)
		else:
			first.set_hat("cowboy")
		grown[change] = "clear %s, then aside %s (its window going to %s)" % [clear, first.paused, first.screen_rect()]
		_check(clear and first.paused and left.intersects(first.screen_rect()),
			"standing just clear of a game, made %s into its way, a mate steps aside at once (%s)"
			% ["twice its size" if change == "size" else "wider by a hat with a brim", grown[change]])
	app.fullscreen.covered = []
	app._apply_fullscreen()
	first.set_hat("")

	app.fullscreen.free()
	app.fullscreen = null
	for each: MateStage in [first, second]:
		each.window.free()
	app.library.close_all()
	app.free()


## A batch that works out each shape it is asked to add in a batch of its own, and puts together
## from those what a real batch should hold: each shape's corners and colours after those of the
## shapes before it, and its triangles pointing at its own corners there. It also counts the
## shapes, and the pieces they were drawn in before solid arcs were drawn in one piece, to check
## a real batch against (see _test_drawing_in_one_go).
class CountingBatch extends ShapeBatch:
	## How many shapes it was asked to add (each call of add_fill, add_outline and add_stroke).
	var asked := 0
	## How many corners those shapes have, each worked out on its own.
	var corners := 0
	## How many shapes there would be if each line along a path were a line for each of its
	## straight pieces, as solid arcs were drawn before they were drawn in one piece.
	var pieces := 0
	## How many of the shapes it was asked to add are in each colour (a [Color] to a number), to
	## tell a drawing's parts apart by the colours they are painted in.
	var by_colour := {}
	## Of those shapes, each worked out on its own: how many corners of their triangles are not
	## among that shape's own corners, and how many of its corners are short of a colour or have
	## one too many. 0 when every shape is whole (a real batch made of them can be drawn).
	var strays := 0

	## Counts a filled shape and adds it.
	func add_fill(points: PackedVector2Array, color: Color, xform: Transform2D = Transform2D.IDENTITY) -> void:
		var one := ShapeBatch.new()
		one.add_fill(points, color, xform)
		_count(one, 1, color)

	## Counts an outline and adds it.
	func add_outline(points: PackedVector2Array, color: Color, width: float,
			xform: Transform2D = Transform2D.IDENTITY) -> void:
		var one := ShapeBatch.new()
		one.add_outline(points, color, width, xform)
		_count(one, 1, color)

	## Counts a line along a path, as one piece for each straight part of it, and adds it.
	func add_stroke(points: PackedVector2Array, color: Color, width: float,
			xform: Transform2D = Transform2D.IDENTITY) -> void:
		var one := ShapeBatch.new()
		one.add_stroke(points, color, width, xform)
		_count(one, points.size() - 1, color)

	## Counts one shape in [param color], as [param as_pieces] pieces, and adds [param one], the
	## batch it was worked out in, after the shapes so far.
	func _count(one: ShapeBatch, as_pieces: int, color: Color) -> void:
		asked += 1
		pieces += as_pieces
		by_colour[color] = by_colour.get(color, 0) + 1
		strays += absi(one.colors.size() - one.vertices.size())
		for i in one.indices:
			strays += 1 if i < 0 or i >= one.vertices.size() else 0
		corners += one.vertices.size()
		var base := vertices.size()
		vertices.append_array(one.vertices)
		colors.append_array(one.colors)
		for i in one.indices:
			indices.append(base + i)
		shapes += one.shapes


## Drawing in one go: the shapes of a mate's drawing (its shadow, a character drawn in code, the
## sparkles) are collected in one [ShapeBatch] and handed to Godot as one piece, which is one draw
## call, instead of a draw call and two new buffers for every shape. Without a screen nothing is
## drawn, so what is checked is what is handed over ([member ShapeBatch.sent] counts the pieces).
## Also: with several mates, one that moves all the time has only its own window drawn again.
func _test_drawing_in_one_go() -> void:
	print("Performance: a mate's shapes are drawn in one go")
	# The triangles of a batch are each shape's own, one shape after the other.
	var oval := Painter.ellipse_pixels(Vector2(40.0, 30.0), 20.0, 12.0)
	var box := Painter.round_rect_pixels(Vector2(10.0, 50.0), 30.0, 20.0, 6.0)
	var one := ShapeBatch.new()
	one.add_fill(oval, Color.RED)
	var two := ShapeBatch.new()
	two.add_outline(box, Color(0.0, 0.0, 1.0, 0.5), 2.0)
	var all := ShapeBatch.new()
	all.add_fill(oval, Color.RED)
	all.add_outline(box, Color(0.0, 0.0, 1.0, 0.5), 2.0)
	all.add_fill(oval, Color.RED)
	var n := oval.size()
	var m := box.size()
	_check(one.vertices.size() == 2 * n + 1 and one.indices.size() == 9 * n and one.colors.size() == one.vertices.size()
			and two.vertices.size() == 4 * m and two.indices.size() == 18 * m and two.colors.size() == two.vertices.size(),
		"a filled shape is a fan with a soft rim (3 triangles a point), an outline four rings (6 triangles a point)")
	# (Each shape's triangles point at its own corners, which come after the shapes before it.)
	var expected := one.indices.duplicate()
	for i in two.indices:
		expected.append(i + one.vertices.size())
	for i in one.indices:
		expected.append(i + one.vertices.size() + two.vertices.size())
	_check(all.vertices == one.vertices + two.vertices + one.vertices and all.colors == one.colors + two.colors + one.colors
			and all.indices == expected and all.shapes == 3,
		"three shapes in one batch are the very triangles of each on its own, in the order they were added")
	var stretched := Transform2D(0.7, Vector2(1.5, 0.8), 0.3, Vector2(3.0, -2.0))
	var placed := ShapeBatch.new()
	placed.add_fill(oval, Color.RED, stretched)
	var same_corners := placed.vertices.size() == one.vertices.size()
	for i in range(mini(placed.vertices.size(), one.vertices.size())):
		same_corners = same_corners and placed.vertices[i].is_equal_approx(stretched * one.vertices[i])
	_check(same_corners and placed.indices == one.indices and placed.colors == one.colors,
		"a shape added turned and stretched is the shape worked out first and then moved, as Godot draws it with that transform")

	# Remix in a mate's window, drawn as the window draws him, with a poke's hearts floating up.
	var library := CharacterLibrary.new()
	library.scan()
	var clock := BeatClock.new()
	var settings := AppSettings.new()
	settings.persist = false
	var remix := library.load_character("remix")
	var brain := MateBrain.new(clock, Conductor.new(clock), settings, remix, RandomNumberGenerator.new())
	brain.height = 150.0
	brain.left_x = 0.0
	brain.right_x = 1600.0
	brain.floor_y = 900.0
	brain.place(800.0, 900.0)
	var view := MateView.new()
	view.brain = brain
	view.use_character(remix)
	view.character_height = 150.0
	view.origin = Vector2(672.0, 615.0)
	brain.poke()
	brain.update(1.0 / 30.0)
	var feet := Transform2D(0.0, Vector2(128.0, 285.0))
	var frame := view.current_frame()
	# What he asks the painter for, counted shape by shape, and then what is collected of it.
	var counted := CountingBatch.new()
	(remix as DrawnCharacter).add_shapes(counted, view, feet, 150.0, frame)
	var painted := ShapeBatch.new()
	var before := ShapeBatch.sent
	(remix as DrawnCharacter).add_shapes(painted, view, feet, 150.0, frame)
	_check(painted.shapes == counted.asked and painted.vertices.size() == counted.corners and counted.asked > 1
			and ShapeBatch.sent == before,
		"Remix is %d shapes, collected as he is painted rather than drawn one by one: every one he paints (%d), with as many corners (%d of %d)"
			% [painted.shapes, counted.asked, painted.vertices.size(), counted.corners])
	# (A shape that leaves a corner without a colour, or puts a triangle on a corner not its own,
	# does the same in the worked-out batch, so the two still agree. So the colours are counted
	# against the corners too, and each shape's triangles against its own corners: Godot draws
	# nothing of a batch with a corner short of a colour.)
	_check(painted.vertices == counted.vertices and painted.colors == counted.colors and painted.indices == counted.indices
			and not counted.is_empty() and painted.colors.size() == painted.vertices.size() and _loose_corners(painted) == 0
			and counted.strays == 0,
		"each of them is the shape worked out on its own, corner for corner and colour for colour, after the shapes before it, with its triangles on its own corners (%d of %d triangles; %d colours for %d corners, %d triangle corners not on one, %d not on their own shape's or short of a colour)"
			% [painted.indices.size() / 3, counted.indices.size() / 3, painted.colors.size(), painted.vertices.size(),
				_loose_corners(painted), counted.strays])
	_check(counted.pieces > 100,
		"and he is as much as he was before solid arcs were drawn in one piece: more than 100 shapes, a line along a path counted as a line for each of its pieces (%d)"
			% counted.pieces)
	_check_remix_parts(remix, counted, frame)
	view._draw()
	_check(ShapeBatch.sent - before == 1 and not brain.particles.items.is_empty() and view._shapes.is_empty(),
		"his window draws him, his shadow and the hearts in one piece (%d)" % (ShapeBatch.sent - before))
	# The same shared drawing, used on its own (as Buddy Studio's preview does): one piece a call.
	before = ShapeBatch.sent
	MateRenderer.draw_floor(view, Vector2(128.0, 285.0), 150.0, 0.66, 0.0, 1.0, 2.3)
	var note := Particle.new()
	note.kind = Particle.Kind.NOTE
	note.size = 0.1
	note.life = 0.5
	MateRenderer.draw_particle(view, note, Vector2(100.0, 100.0), 150.0)
	_check(ShapeBatch.sent - before == 2, "the shadow under the dance-floor lights, and a note, are one piece each (%d in all)" % (ShapeBatch.sent - before))
	view.free()

	# Several mates in windows of their own, one dancing between two standing about: the dancer's
	# window is drawn and shown again on every frame, the others' only for their own new pictures,
	# and bumping into nobody never moves them or draws them again.
	var app := _quiet_app()
	var windows: Array[Window] = []
	var ids := ["kori", "remix", "lark"]
	for k in range(ids.size()):
		var window := Window.new()
		windows.append(window)
		var stage := TwoScreenStage.new()
		window.add_child(stage)
		stage.setup(app, window, MateSettings.new(ids[k]))
		stage.place_on_screen(0.5)
		stage.brain.place(400.0 + 600.0 * k, stage.brain.floor_y)
		stage.brain.wake()
		app.stages.append(stage)
	for i in range(10):
		for stage in app.stages:
			stage._process(1.0 / 30.0)
	app.stages[1].brain.start_random_dance(2, false)
	var dancer_missed := 0
	var others_touched := 0
	var bumped := 0
	for i in range(60):
		var drawn: Array[bool] = []
		for stage in app.stages:
			RenderingServer.viewport_set_update_mode(stage.window.get_viewport_rid(), RenderingServer.VIEWPORT_UPDATE_DISABLED)
			var count := stage.redraw_count
			stage._process(1.0 / 30.0)
			drawn.append(stage.redraw_count > count)
		var counts: Array[int] = []
		var places: Array[Vector2i] = []
		for stage in app.stages:
			counts.append(stage.redraw_count)
			places.append(stage.window.position)
		app._bumped_frame = -1
		app.bump_mates(1.0 / 30.0)
		for k in range(app.stages.size()):
			var stage := app.stages[k]
			var once := RenderingServer.viewport_get_update_mode(stage.window.get_viewport_rid()) == RenderingServer.VIEWPORT_UPDATE_ONCE
			if k == 1:
				dancer_missed += 0 if once and drawn[k] else 1
			else:
				others_touched += 0 if once == drawn[k] else 1
				bumped += 0 if stage.redraw_count == counts[k] and stage.window.position == places[k] else 1
	_check(app.stages[1].brain.is_dancing() and dancer_missed == 0 and others_touched == 0,
		"a dancing mate's window is drawn again on every frame, and the others' only when they change (missed %d, others %d)" % [dancer_missed, others_touched])
	_check(bumped == 0, "and the bump moves or redraws none of the mates standing apart (%d times)" % bumped)
	for stage in app.stages:
		stage.free()
	for window in windows:
		window.free()
	app.library.close_all()  # (its buddies' background work is called off and waited for)
	app.free()
	library.close_all()


## Checks that every part of Remix is among [param counted], the shapes he asked to be painted in
## the pose of [param frame] (just poked, with hearts for eyes), by how many shapes are in each of
## his colours (see _test_drawing_in_one_go). His legs, torso, either arm, his face, his
## headphones' band or an ear cup left out each leaves at least one colour short.
func _check_remix_parts(remix: CharacterBase, counted: CountingBatch, frame: CharacterFrame) -> void:
	var palette: Dictionary = (remix.get_script() as Script).get_script_constant_map()
	# The shapes in each colour, and what paints them.
	var expected := {
		"LIMB": 2, # both legs, a tube each
		"GREY": 4, # the two stripes on each sneaker
		"HOODIE": 5, # the hoodie, and each sleeve in two lines
		"HOODIE_DARK": 5, # the hem, the pocket, the hood and both cuffs
		"VISOR": 2, # the equaliser's panel on his chest, and his visor
		"SHELL": 1, # his head
		"SHELL_LIGHT": 1, # the shine along its top
		"GLOSS": 2, # the two streaks of shine on the visor
		"LED": 7, # the LED face: two hearts of three shapes each, and a smile
		"LED_GLOW": 20, # its glow (the smile's in 12 pieces), and a ring of it in each ear cup
		"PINK": 7, # the rings in the ear cups, the sneakers' stripes, the drawstrings' ends, a bar of the equaliser
		"WHITE": 9, # the headphone band, both ear cups, both gloves, both sneakers and both drawstrings
		"OUTLINE": 16, # round the band, the head, the ear cups, the hoodie, the hood, the sleeves, the gloves, the legs and the sneakers
	}
	var shapes := {}
	for name: String in expected:
		shapes[name] = counted.by_colour.get(palette.get(name, Color.TRANSPARENT), 0)
	var wrong := _part_counts_off(expected, shapes)
	_check(wrong == "" and frame.limbs.face == LimbPose.Face.LOVE,
		"every part of him is painted: legs, torso, both arms, head, face (%s) and headphones, as many shapes in each of his colours as they paint (%s)"
			% [LimbPose.Face.keys()[frame.limbs.face], wrong if wrong != "" else "all as expected"])
	var fewer := _part_counts_off({"GLOSS": 2}, {"GLOSS": 1})
	var more := _part_counts_off({"GLOSS": 2}, {"GLOSS": 3})
	_check(fewer.begins_with("fewer than the table") and not fewer.contains("more") and fewer.contains("_check_remix_parts")
			and more.begins_with("more than the table") and not more.contains("fewer") and more.contains("_check_remix_parts"),
		"(and a count that is off says whether there are fewer shapes than the table says or more, and either way where the table is: \"%s\" and \"%s\")" % [fewer, more])


## What is off in [param counted] (colour name -> shapes) against [param expected], or "" if
## nothing is: fewer shapes than the table (a part of him not painted, or his drawing changed on
## purpose) apart from more (detail added to him, or a shape painted twice). Either way it says
## where the table is, for when his look was changed on purpose.
func _part_counts_off(expected: Dictionary, counted: Dictionary) -> String:
	var fewer: Array[String] = []
	var more: Array[String] = []
	for name: String in expected:
		var shapes: int = counted.get(name, 0)
		if shapes < expected[name]:
			fewer.append("%s %d of %d" % [name, shapes, expected[name]])
		elif shapes > expected[name]:
			more.append("%s %d, %d expected" % [name, shapes, expected[name]])
	var off: Array[String] = []
	if not fewer.is_empty():
		off.append("fewer than the table (a part not painted, or the drawing changed on purpose): " + ", ".join(fewer))
	if not more.is_empty():
		off.append("more than the table (detail added, or a shape painted twice): " + ", ".join(more))
	if not off.is_empty():
		off.append("if Remix's look was changed on purpose, update the table in _check_remix_parts")
	return "; ".join(off)


## A drawn character such as people made before the painter collected its shapes to draw them
## in one go: between two of the painter's shapes it draws a box on the painter's canvas itself,
## and it may set a transform of its own there for a second box (see
## _test_drawing_on_the_canvas). (It draws through RenderingServer, which is what
## canvas.draw_rect and canvas.draw_set_transform_matrix do, without their check that this is
## inside _draw(), so the test needs no screen.)
class CanvasDrawer extends DrawnCharacter:
	## The box drawn on the canvas, in the painter's pixels.
	const BOX := Rect2(60.0, -160.0, 12.0, 8.0)
	## The second box, drawn with the character's own transform.
	const OWN_BOX := Rect2(5.0, 5.0, 10.0, 10.0)
	## The character's own transform for the second box, in the canvas's pixels.
	const OWN := Transform2D(0.0, Vector2(900.0, 700.0))
	## Whether to draw the second box.
	var own_transform := false
	## How many batches had been drawn, in the whole app, just before and just after the
	## canvas was asked for.
	var sent_before := 0
	var sent_after := 0
	## Whether every shape so far was on the canvas when it was handed over.
	var emptied := false
	## The corners of the shapes collected before the canvas was asked for.
	var before := PackedVector2Array()

	## A white body turned by 30 degrees about its middle, the box on the canvas while it is
	## turned, then a red ball, not turned.
	func paint(p: Painter, _frame: CharacterFrame) -> void:
		p.push_rotation(0.0, 0.5, 30.0)
		p.oval(Color.WHITE, 0.0, 0.5, 0.2, 0.3)
		before = p.shapes.vertices.duplicate()
		sent_before = ShapeBatch.sent
		var canvas := p.canvas
		emptied = p.shapes.is_empty()
		sent_after = ShapeBatch.sent
		RenderingServer.canvas_item_add_rect(canvas.get_canvas_item(), BOX, Color.BLUE)
		if own_transform:
			RenderingServer.canvas_item_add_set_transform(p.canvas.get_canvas_item(), OWN)
			RenderingServer.canvas_item_add_rect(p.canvas.get_canvas_item(), OWN_BOX, Color.GREEN)
		p.pop()
		p.oval(Color.RED, 0.0, 0.2, 0.1, 0.1)


## A drawn character that draws on the painter's canvas itself still has that drawing shown, on
## top of the shapes drawn before it and placed and turned like them, while the rest of its
## shapes are still drawn in one go. (Godot works out how far a canvas's drawing reaches from
## what was drawn on it, with each part's transform: that is how the checks see where it went.)
func _test_drawing_on_the_canvas() -> void:
	print("Performance: a drawn character may still draw on the painter's canvas itself")
	var feet := Vector2(500.0, 400.0)
	var place := Transform2D(0.0, feet) * Transform2D.FLIP_X
	var pivot := Vector2(0.0, -50.0)
	var turned := place * Transform2D(0.0, pivot) * Transform2D(30.0 * Ease.DEG, Vector2.ZERO) * Transform2D(0.0, -pivot)
	var drawer := CanvasDrawer.new()
	for own in [false, true]:
		drawer.own_transform = own
		var canvas := Node2D.new()
		# As a mate's window draws it: its shadow first, in the same batch.
		var batch := ShapeBatch.new()
		batch.add_fill(Painter.ellipse_pixels(feet, 40.0, 8.0), Color(0.0, 0.0, 0.0, 0.24))
		drawer.add_shapes(batch, canvas, place, 100.0, CharacterFrame.new())
		var after := batch.vertices.duplicate()
		var remaining := batch.shapes
		batch.draw_on(canvas)
		var expected := _bounds(drawer.before + after + turned * _corners(CanvasDrawer.BOX))
		if own:
			expected = expected.merge(_bounds(CanvasDrawer.OWN * _corners(CanvasDrawer.OWN_BOX)))
		var reach := RenderingServer.debug_canvas_item_get_rect(canvas.get_canvas_item())
		if not own:
			_check(drawer.emptied and drawer.sent_after - drawer.sent_before == 1 and remaining == 1,
				"asking for the canvas draws the shadow and the shapes so far first, in one piece (%d), and the rest are still collected (%d)"
					% [drawer.sent_after - drawer.sent_before, remaining])
			_check(reach.is_equal_approx(expected),
				"what it draws there is placed, flipped and turned like its shapes (%s, expected %s)" % [reach, expected])
		else:
			_check(reach.is_equal_approx(expected),
				"and a transform of its own set on the canvas holds while it keeps drawing there (%s, expected %s)" % [reach, expected])
		canvas.free()


## The four corners of [param rect].
func _corners(rect: Rect2) -> PackedVector2Array:
	return PackedVector2Array([rect.position, Vector2(rect.end.x, rect.position.y), rect.end,
		Vector2(rect.position.x, rect.end.y)])


## The smallest box round all of [param points].
func _bounds(points: PackedVector2Array) -> Rect2:
	var box := Rect2(points[0], Vector2.ZERO)
	for pt in points:
		box = box.expand(pt)
	return box


## Collected shapes are still placed where they belong: the painter places, flips and turns a
## buddy drawn in code (and its head) itself, and each particle is drawn where it is, turned.
## (Godot used to do this, from the transform the canvas was drawing with.)
func _test_drawn_in_place() -> void:
	print("Performance: shapes collected to be drawn in one go are still put in their place")
	var library := CharacterLibrary.new()
	library.scan()
	var remix := library.load_character("remix") as DrawnCharacter
	var canvas := Node2D.new()
	var feet := Vector2(128.0, 285.0)
	var frame := CharacterFrame.new()
	var at_origin := ShapeBatch.new()
	remix.add_shapes(at_origin, canvas, Transform2D.IDENTITY, 150.0, frame)
	var placed := ShapeBatch.new()
	remix.add_shapes(placed, canvas, Transform2D(0.0, feet), 150.0, frame)
	var flipped := ShapeBatch.new()
	remix.add_shapes(flipped, canvas, Transform2D(0.0, feet) * Transform2D.FLIP_X, 150.0, frame)
	var moved_right := placed.vertices.size() == at_origin.vertices.size() and not at_origin.is_empty()
	var mirrored := flipped.vertices.size() == at_origin.vertices.size()
	for i in range(mini(at_origin.vertices.size(), mini(placed.vertices.size(), flipped.vertices.size()))):
		var v := at_origin.vertices[i]
		moved_right = moved_right and placed.vertices[i].is_equal_approx(v + feet)
		mirrored = mirrored and flipped.vertices[i].is_equal_approx(Vector2(feet.x - v.x, feet.y + v.y))
	_check(moved_right and mirrored,
		"Remix painted with his feet at %s is Remix painted at the corner moved there, corner for corner; flipped, his mirror image" % feet)

	# The painter's own turns: a shape drawn between push_rotation and pop is turned about the
	# pivot, then placed; the shapes before and after are only placed.
	var painted := ShapeBatch.new()
	var painter := Painter.new(canvas, Transform2D(0.0, feet), 100.0, painted)
	for k in range(3):
		if k == 1:
			painter.push_rotation(0.0, 0.5, 90.0)
		painter.oval(Color.WHITE, 0.3, 0.6, 0.1, 0.05)
		if k == 1:
			painter.pop()
	var oval := Painter.ellipse_pixels(Vector2(30.0, -60.0), 10.0, 5.0)
	var straight := ShapeBatch.new()
	straight.add_fill(oval, Color.WHITE, Transform2D(0.0, feet))
	var pivot := Vector2(0.0, -50.0)
	var quarter := ShapeBatch.new()
	quarter.add_fill(oval, Color.WHITE, Transform2D(0.0, feet + pivot) * Transform2D(PI / 2.0, Vector2.ZERO) * Transform2D(0.0, -pivot))
	var one := straight.vertices.size()
	_check(painted.vertices.size() == 3 * one and _same_corners(painted.vertices.slice(0, one), straight.vertices)
			and _same_corners(painted.vertices.slice(one, 2 * one), quarter.vertices)
			and _same_corners(painted.vertices.slice(2 * one), straight.vertices),
		"a shape the painter draws while turned (push_rotation) is turned about the pivot and placed; before and after (pop), only placed")

	# Remix's head tilts on his neck: his head's corners turn about one point, the rest stay put.
	var tilted_frame := CharacterFrame.new()
	tilted_frame.limbs = frame.limbs.copy()
	tilted_frame.limbs.head_tilt = 25.0
	var tilted := ShapeBatch.new()
	remix.add_shapes(tilted, canvas, Transform2D(0.0, feet), 150.0, tilted_frame)
	var first_moved := 0
	while first_moved < mini(tilted.vertices.size(), placed.vertices.size()) \
			and tilted.vertices[first_moved].is_equal_approx(placed.vertices[first_moved]):
		first_moved += 1
	var turn := 25.0 * Ease.DEG
	var head_turned := tilted.vertices.size() == placed.vertices.size() and first_moved > 0 \
			and first_moved < placed.vertices.size()
	if head_turned:
		# (Turning about a point o is v -> o + (v - o) turned, so v turned is off by the same
		# o - o turned for every corner.)
		var offset := tilted.vertices[first_moved] - placed.vertices[first_moved].rotated(turn)
		for i in range(first_moved, placed.vertices.size()):
			head_turned = head_turned and (tilted.vertices[i] - placed.vertices[i].rotated(turn)).is_equal_approx(offset)
	_check(head_turned,
		"tilting Remix's head turns the corners from his head on (%d of %d) about one point, and leaves the rest where they were" % [placed.vertices.size() - first_moved, placed.vertices.size()])

	# Particles: each kind drawn somewhere else is drawn there, every corner moved by as much;
	# a note or a sparkle turned is turned about its middle.
	var shift := Vector2(37.0, -21.0)
	var all_moved := true
	var all_turned := true
	for kind in Particle.Kind.values():
		var p := Particle.new()
		p.kind = kind
		p.size = 0.1
		p.life = 0.6
		p.max_life = 1.0
		p.rot = 0.4
		p.wobble = 0.3
		var here := ShapeBatch.new()
		MateRenderer.draw_particle(canvas, p, Vector2(300.0, 200.0), 150.0, here)
		var there := ShapeBatch.new()
		MateRenderer.draw_particle(canvas, p, Vector2(300.0, 200.0) + shift, 150.0, there)
		var moved := not here.is_empty() and there.vertices.size() == here.vertices.size()
		for i in range(mini(here.vertices.size(), there.vertices.size())):
			moved = moved and there.vertices[i].is_equal_approx(here.vertices[i] + shift)
		all_moved = all_moved and moved
		if kind == Particle.Kind.NOTE or kind == Particle.Kind.STAR:
			p.rot += 0.9
			var spun := ShapeBatch.new()
			MateRenderer.draw_particle(canvas, p, Vector2(300.0, 200.0), 150.0, spun)
			# (Each shape's first corner is its middle: a note's head, a sparkle's centre.)
			var middle := here.vertices[0]
			var turned := spun.vertices.size() == here.vertices.size()
			for i in range(mini(here.vertices.size(), spun.vertices.size())):
				turned = turned and spun.vertices[i].is_equal_approx(middle + (here.vertices[i] - middle).rotated(0.9))
			all_turned = all_turned and turned and not spun.vertices[1].is_equal_approx(here.vertices[1])
	_check(all_moved, "every kind of particle drawn %s further on has every corner moved by as much" % shift)
	_check(all_turned, "a note or a sparkle turned further is turned about its middle")
	canvas.free()
	library.close_all()


## A solid arc (Remix's headphone band, his face's lines) is one shape of far fewer triangles
## than a line for each of its pieces, over the same ground; a see-through one (a glow) is drawn
## as before, a line for each piece, so it keeps its look. A solid arc of a whole turn or more is a
## ring of one turn. (What a solid arc's line covers: _test_solid_arc_coverage.)
func _test_drawing_arcs_in_one_piece() -> void:
	print("Performance: a solid arc is drawn as one line, not a line for each piece")
	var canvas := Node2D.new()
	var place := Transform2D(0.0, Vector2(200.0, 300.0))
	var pieces := ShapeBatch.new()
	var by_piece := Painter.new(canvas, place, 150.0, pieces)
	var arc := ShapeBatch.new()
	var at_once := Painter.new(canvas, place, 150.0, arc)
	var white := Color("#f4f5fb")
	# Remix's headphone band, as twelve lines (how it was drawn) and as an arc.
	var path := PackedVector2Array()
	for i in range(13):
		var a := (12.0 + 156.0 * i / 12.0) * Ease.DEG
		path.append(Vector2(0.275 * cos(a), 0.7 + 0.215 * sin(a)))
	for i in range(12):
		by_piece.line(white, 0.068, path[i].x, path[i].y, path[i + 1].x, path[i + 1].y)
	at_once.arc(white, 0.068, 0.0, 0.7, 0.275, 0.215, 12.0, 168.0)
	var tris_by_piece := pieces.indices.size() / 3
	var tris_at_once := arc.indices.size() / 3
	var a_box := _bounds(pieces.vertices)
	var b_box := _bounds(arc.vertices)
	# Every corner of the arc is within half its width and half the soft rim of the path (and a
	# hair more at the outside of a bend, where its side reaches out to the corner).
	var reach := (0.068 * 150.0 * 0.5 + ShapeBatch.FEATHER * 0.5) * 1.01
	var within := not arc.is_empty()
	for v in arc.vertices:
		var near := INF
		for i in range(12):
			var from := place * by_piece.p(path[i].x, path[i].y)
			var to := place * by_piece.p(path[i + 1].x, path[i + 1].y)
			near = minf(near, v.distance_to(Geometry2D.get_closest_point_to_segment(v, from, to)))
		within = within and near <= reach
	_check(arc.shapes == 1 and tris_at_once * 3 < tris_by_piece and within
			and a_box.position.distance_to(b_box.position) < 0.5 and a_box.end.distance_to(b_box.end) < 0.5,
		"a solid arc is one shape of %d triangles instead of %d, within its width of its path and reaching as far (%s, before %s)"
			% [tris_at_once, tris_by_piece, b_box, a_box])

	# A see-through arc: the very lines it was drawn with before.
	var glow := Color("#ff5fd24c")
	var glow_pieces := ShapeBatch.new()
	var glow_by_piece := Painter.new(canvas, place, 150.0, glow_pieces)
	var glow_arc := ShapeBatch.new()
	Painter.new(canvas, place, 150.0, glow_arc).arc(glow, 0.052, 0.1, 0.6, 0.036, 0.04, 20.0, 160.0)
	var prev := Vector2.ZERO
	for i in range(13):
		var a := (20.0 + 140.0 * i / 12.0) * Ease.DEG
		var pt := Vector2(0.1 + cos(a) * 0.036, 0.6 + sin(a) * 0.04)
		if i > 0:
			glow_by_piece.line(glow, 0.052, prev.x, prev.y, pt.x, pt.y)
		prev = pt
	_check(glow_arc.shapes == 12 and glow_arc.vertices == glow_pieces.vertices and glow_arc.indices == glow_pieces.indices
			and glow_arc.colors == glow_pieces.colors,
		"a see-through arc is still a line for each piece, overlapping where they meet as before (%d shapes)" % glow_arc.shapes)

	# A whole turn is a ring: the outline of the ellipse, with no ends.
	var ring := ShapeBatch.new()
	Painter.new(canvas, place, 150.0, ring).arc(white, 0.02, 0.0, 0.5, 0.036, 0.042, 0.0, 360.0)
	var outline := ShapeBatch.new()
	var points := PackedVector2Array()
	for i in range(12):
		var a := (360.0 * i / 12.0) * Ease.DEG
		points.append(Vector2(cos(a) * 0.036, 0.5 + sin(a) * 0.042) * Vector2(150.0, -150.0))
	outline.add_outline(points, white, 0.02 * 150.0, place)
	_check(ring.shapes == 1 and _same_corners(ring.vertices, outline.vertices) and ring.indices == outline.indices,
		"a solid arc all the way round is a ring of %d triangles: the ellipse's outline" % (ring.indices.size() / 3))

	# Further round than a whole turn is that same ring, one turn round: going on would only cut
	# across the ellipse to close up. One and a half turns, one and a quarter, and one and a half
	# the other way round (the same as a whole turn that way).
	var back := ShapeBatch.new()
	Painter.new(canvas, place, 150.0, back).arc(white, 0.02, 0.0, 0.5, 0.036, 0.042, 0.0, -360.0)
	var unlike: Array[String] = []
	for span in [540.0, 450.0, -540.0]:
		var further := ShapeBatch.new()
		Painter.new(canvas, place, 150.0, further).arc(white, 0.02, 0.0, 0.5, 0.036, 0.042, 0.0, span)
		var one_turn := ring if span > 0.0 else back
		if not (further.shapes == 1 and _same_corners(further.vertices, one_turn.vertices) and further.indices == one_turn.indices):
			unlike.append("%d" % span)
	_check(unlike.is_empty() and not back.is_empty(),
		"a solid arc further round than a whole turn (540, 450 and -540 degrees) is the ring of one turn, corner for corner (unlike it: %s)"
			% (", ".join(unlike) if not unlike.is_empty() else "none"))
	canvas.free()


## What a solid arc drawn in one piece covers (see _test_drawing_arcs_in_one_piece), worked out
## from its triangles and their colours: solid in its own colour all along its path, nearly out
## to its sides, and round both ends; a soft rim of its colour along both sides and round both
## ends; nothing further off; and a solid part as big as a line of that width and length with
## half a circle at each end. Checked on both lines of Remix's headphone band, in their colours,
## and on a short arc that is not the same at both ends, drawn flipped; each painted after
## another shape, as it always is in a mate's drawing.
func _test_solid_arc_coverage() -> void:
	print("Performance: a solid arc drawn in one piece covers all of its line, and nothing more")
	var band := Transform2D(0.0, Vector2(200.0, 300.0))
	var flipped := Transform2D(0.0, Vector2(150.0, 250.0)) * Transform2D.FLIP_X
	var found: Array[Dictionary] = [
		_arc_coverage(Color("#15162e"), 0.042 + 0.013 * 2.0, Vector2(0.0, 0.7), Vector2(0.275, 0.215), 12.0, 168.0, band),
		_arc_coverage(Color("#f4f5fb"), 0.042, Vector2(0.0, 0.7), Vector2(0.275, 0.215), 12.0, 168.0, band),
		_arc_coverage(Color("#ff7adb"), 0.03, Vector2(0.1, 0.4), Vector2(0.12, 0.07), 200.0, 260.0, flipped),
	]
	var missed := 0
	var bare := 0
	var stray := 0
	var areas: Array[String] = []
	var sizes_ok := true
	var uncoloured := 0
	var loose := 0
	for one in found:
		missed += one.solid
		bare += one.rim
		stray += one.clear
		areas.append("%.3f" % one.area)
		sizes_ok = sizes_ok and absf(one.area - 1.0) < 0.03
		uncoloured += absi(one.corners - one.colours)
		loose += one.loose
	# (Godot draws nothing of a batch with a corner short of a colour, or a colour too many.)
	_check(uncoloured == 0 and loose == 0,
		"every corner of a solid arc has a colour, and every corner of its triangles is one of its own (%d colours short or too many, %d triangle corners not on one)"
			% [uncoloured, loose])
	_check(missed == 0, "a solid arc is solid in its own colour all along its path, nearly out to its sides, and round both ends, painted after another shape (headphone band, both lines, and a short arc flipped: %d of %d points missed)"
		% [missed, found[0].points + found[1].points + found[2].points])
	_check(bare == 0 and stray == 0, "with a soft rim of its colour along both sides and round both ends, and nothing drawn further off (%d rim points bare, %d points further off covered)"
		% [bare, stray])
	_check(sizes_ok, "and its solid part is as big as a line of its solid width and length with half a circle at each end (%s of that)" % ", ".join(areas))


## Paints a solid arc ([method Painter.arc] in [param ink], [param width] wide, round
## [param middle] with radii [param radii] from [param from] to [param to] degrees, at 150 pixels
## a unit, placed with [param place]) after an oval well away from it, in the same batch, and
## looks at what the arc's triangles cover (see _test_solid_arc_coverage). Returns how many points
## that must be solid in [param ink] are not ("solid"), how many on the soft rim are not covered
## by its colour at all ("rim"), how many further off are covered by anything ("clear"), how many
## points must be solid ("points"), and its solid area over that of a line of its solid width
## (its width less the soft rim) and length with half a circle at each end ("area"). Also how
## many corners and colours the batch has ("corners", "colours"), and how many corners of its
## triangles are not one of its corners ("loose"; see _loose_corners). A triangle on a corner that
## is missing or has no colour covers nothing in the other counts; these count it instead.
func _arc_coverage(ink: Color, width: float, middle: Vector2, radii: Vector2, from: float, to: float,
		place: Transform2D) -> Dictionary:
	var canvas := Node2D.new()
	var batch := ShapeBatch.new()
	var painter := Painter.new(canvas, place, 150.0, batch)
	# (Something painted first, as there always is: the arc's triangles must point at its own
	# corners, which come after the oval's.)
	painter.oval(Color("#5a5fcf"), middle.x + 1.0, middle.y + 1.0, 0.1, 0.08)
	painter.arc(ink, width, middle.x, middle.y, radii.x, radii.y, from, to)
	canvas.free()
	# The path it follows, in the canvas's pixels: the arc's twelve straight pieces.
	var path := PackedVector2Array()
	for i in range(13):
		var a := (from + (to - from) * i / 12.0) * Ease.DEG
		path.append(place * painter.p(middle.x + cos(a) * radii.x, middle.y + sin(a) * radii.y))
	# Solid out to core either side of the path, fading out to edge (as the capsules were).
	var core := (width * 150.0 - ShapeBatch.FEATHER) * 0.5
	var edge := core + ShapeBatch.FEATHER
	var rim_at := core + ShapeBatch.FEATHER * 0.5
	var solid := PackedVector2Array()
	var rim := PackedVector2Array()
	var clear := PackedVector2Array([place * painter.p(middle.x, middle.y)])
	var length := 0.0
	for i in range(12):
		var along := path[i + 1] - path[i]
		length += along.length()
		var side := along.orthogonal().normalized()
		# (A third of the way along and two thirds, away from the lines between triangles.)
		for t in [0.3, 0.7]:
			var at: Vector2 = path[i] + along * t
			solid.append_array([at, at + side * core * 0.6, at - side * core * 0.6])
			rim.append_array([at + side * rim_at, at - side * rim_at])
			clear.append_array([at + side * (edge + 1.0), at - side * (edge + 1.0)])
	# Past each end, a little to either side of straight on (straight on is a line between triangles).
	for end in [[path[12], path[11]], [path[0], path[1]]]:
		var tip: Vector2 = end[0]
		var out := (tip - (end[1] as Vector2)).normalized()
		for turn in [-0.3, 0.3]:
			solid.append(tip + out.rotated(turn) * core * 0.5)
			rim.append(tip + out.rotated(turn) * rim_at)
		clear.append(tip + out * (edge + 1.0))
	var found := {"solid": 0, "rim": 0, "clear": 0, "points": solid.size(), "corners": batch.vertices.size(),
		"colours": batch.colors.size(), "loose": _loose_corners(batch)}
	for pt in solid:
		found.solid += 0 if _covered(batch, pt, ink, true) else 1
	for pt in rim:
		found.rim += 0 if _covered(batch, pt, ink, false) else 1
	for pt in clear:
		found.clear += 1 if _covered_at_all(batch, pt) else 0
	found.area = _solid_area(batch, ink) / (2.0 * core * length + PI * core * core)
	return found


## True when [param point] is inside one of [param batch]'s triangles whose three corners are all
## of [param ink]'s colour: at any alpha, or, with [param solid_only], [param ink] itself.
func _covered(batch: ShapeBatch, point: Vector2, ink: Color, solid_only: bool) -> bool:
	for t in range(0, batch.indices.size(), 3):
		if _inked(batch, t, ink, solid_only) and _inside(batch, t, point):
			return true
	return false


## True when [param point] is inside any of [param batch]'s triangles, whatever its colour.
func _covered_at_all(batch: ShapeBatch, point: Vector2) -> bool:
	for t in range(0, batch.indices.size(), 3):
		if _inside(batch, t, point):
			return true
	return false


## The area, in square pixels, of [param batch]'s triangles whose corners are all [param ink].
func _solid_area(batch: ShapeBatch, ink: Color) -> float:
	var area := 0.0
	for t in range(0, batch.indices.size(), 3):
		if not _inked(batch, t, ink, true):
			continue
		var a := batch.vertices[batch.indices[t]]
		area += absf((batch.vertices[batch.indices[t + 1]] - a).cross(batch.vertices[batch.indices[t + 2]] - a)) * 0.5
	return area


## True when the three corners of [param batch]'s triangle starting at index [param t] are all
## of [param ink]'s colour: at any alpha, or, with [param solid_only], [param ink] itself. False,
## with no script error, when one of them is missing or has no colour: _arc_coverage counts every
## such corner as a fault of its own (see _loose_corners).
func _inked(batch: ShapeBatch, t: int, ink: Color, solid_only: bool) -> bool:
	for k in range(3):
		if not _has_corner(batch, t + k, true):
			return false
		var corner := batch.colors[batch.indices[t + k]]
		if Color(corner, 1.0) != Color(ink, 1.0) or (solid_only and corner.a != ink.a):
			return false
	return true


## True when [param point] is inside [param batch]'s triangle starting at index [param t]. False,
## with no script error, when one of its corners is missing: _arc_coverage counts every such
## corner as a fault of its own (see _loose_corners).
func _inside(batch: ShapeBatch, t: int, point: Vector2) -> bool:
	for k in range(3):
		if not _has_corner(batch, t + k, false):
			return false
	return Geometry2D.point_is_inside_triangle(point, batch.vertices[batch.indices[t]],
		batch.vertices[batch.indices[t + 1]], batch.vertices[batch.indices[t + 2]])


## True when index [param at] of [param batch]'s triangles is there and points at one of its
## corners, and, with [param coloured], at one with a colour.
func _has_corner(batch: ShapeBatch, at: int, coloured: bool) -> bool:
	if at < 0 or at >= batch.indices.size():
		return false
	var corner := batch.indices[at]
	return corner >= 0 and corner < batch.vertices.size() and (not coloured or corner < batch.colors.size())


## How many corners of [param batch]'s triangles are not one of its corners: an index before the
## first corner or past the last, or one of a triangle left with fewer than three. (Such a batch
## cannot be drawn as it was meant to be; looked up here, such a corner would only stop the check
## with a script error.)
func _loose_corners(batch: ShapeBatch) -> int:
	var loose := batch.indices.size() % 3
	for corner in batch.indices:
		loose += 1 if corner < 0 or corner >= batch.vertices.size() else 0
	return loose


## True when [param a] and [param b] are the same corners, give or take rounding.
func _same_corners(a: PackedVector2Array, b: PackedVector2Array) -> bool:
	if a.size() != b.size():
		return false
	for i in range(a.size()):
		if not a[i].is_equal_approx(b[i]):
			return false
	return true


# ---- Editing characters (Buddy Studio's Animations tab) ------------------------------------------

## The Animations tab, driven through its own buttons and boxes the way a person would, on
## throwaway buddies: adding animations (from a picture, a sprite sheet, a GIF, frames), switching
## between them, renaming, removing, Undo and saving, and what becomes of changes that are not
## saved when another buddy is picked, the files change underneath, or the Studio is closed.
## Only the scratch folder is searched for buddies, and nothing is saved or added unless the
## editor is on a throwaway buddy there, so these checks can never change the buddies that ship
## with the app (a last check makes sure of it).
func _test_character_editing() -> void:
	print("Editing characters")
	var dest := _editing_scratch()
	BuddyImporter._remove_tree(dest)
	var shipped := _files_with_times(CharacterLibrary.APP_FOLDER)
	var config := BuddyConfig.new()
	config.characters_search = PackedStringArray([dest])
	config.characters_save_to = dest
	BuddyConfig.use(config)
	var made := BuddyImporter.create("Edit Me", dest)
	var made_other := BuddyImporter.create("Other One", dest)
	_check(made.ok and made_other.ok and made.folder == dest.path_join("edit-me") and made_other.folder == dest.path_join("other-one"),
		"the throwaway buddies to edit are made in the scratch folder")
	if made.ok and made_other.ok:
		_edit_throwaway_buddies(dest)

	var restore := BuddyConfig.new()
	restore.characters_search = PackedStringArray(["res://characters"])
	BuddyConfig.use(restore)
	BuddyImporter._remove_tree(SCRATCH)
	_check(_files_with_times(CharacterLibrary.APP_FOLDER) == shipped, "editing changed no file of the buddies that ship with the app")


## The editing checks proper, in a Buddy Studio that only knows the throwaway buddies in
## [param dest].
func _edit_throwaway_buddies(dest: String) -> void:
	var settings := AppSettings.new()
	settings.persist = false
	var studio: Node = load("res://tools/buddy_studio.tscn").instantiate()
	studio.set("hosted", true)
	studio.set("settings", settings)
	root.add_child(studio)
	studio.call("select_id", "edit-me")
	studio.call("show_tab", "animations")
	var editor: Node = studio.call("tab", "animations")
	var folder := dest.path_join("edit-me")
	var listed: Array = editor.get("_folders")
	_check(editor.get("_dir") == folder and not listed.is_empty() and listed.all(func(f: String) -> bool: return f.begins_with(dest + "/")),
		"the Animations tab lists only the throwaway buddies, and opens the one picked")

	if editor.get("_dir") == folder:
		_check_adding_animations(editor)
		_check_saving_animations(editor, folder)
		_check_unsaved_changes(studio, editor, dest)
		_check_adding_pictures(editor, folder)
		_check_same_names(studio, editor, folder)
		_check_odd_places(studio, editor, dest)
		_check_editing_edge_cases(studio, editor, dest)
		_check_touched_up_pictures(studio, editor, dest)
		_check_renamed_then_touched_up(studio, editor, dest)
		_check_changes_on_disk(studio, editor, dest)
		_check_borrowed_frames(studio, editor, dest)
		_check_adding_then_undo(studio, editor, dest)
		_check_undo_after_replacing(studio, editor, dest)
		_check_replacing_a_borrowed_picture(studio, editor, dest)
		_check_saving_over_hand_edits(studio, editor, dest)
		_check_saving_keeps_grips(studio, editor, dest)
		_check_adding_keeps_pictures(studio, editor, dest)
		_check_adding_over_hand_edits(studio, editor, dest)
		_check_merging_layouts_and_sizes(studio, editor, dest)
		_check_layouts_against_times(studio, editor, dest)
		_check_adding_from_other_tabs(studio, editor, dest)
		_check_adding_from_other_tabs_as_here(studio, editor, dest)
		_check_typed_name_then_adding(studio, editor, dest)
	studio.free()
	_check_adding_never_deletes(dest)
	_check_adding_never_writes_over(dest)
	_check_adding_keeps_hidden_files(dest)
	_check_adding_keeps_linked_folders(dest)
	_check_adding_to_a_linked_buddy(dest)
	_check_links_that_lead_nowhere(dest)
	_check_links_followed_from_where_they_are()
	_check_adding_keeps_what_is_in_the_folder(dest)


## Adding animations, switching between them, changing them, renaming, removing and Undo.
func _check_adding_animations(editor: Node) -> void:
	_type_animation_name(editor, "spin")
	_check(editor.get("_key") == "dance_spin" and _picked_clip(editor) == "dance_spin"
		and (editor.get("_columns") as SpinBox).value == 8 and (editor.get("_rows") as SpinBox).value == 2
		and (editor.get("_frames") as Array).size() == 16, "a new animation is picked at once, showing its picture and grid")
	_check(editor.call("has_unsaved_changes") and (editor.get("_unsaved") as Label).visible
		and (editor.get("_status") as Label).text.begins_with("Added dance_spin"),
		"it shows as not saved yet, and the message says what to do next")
	_choose_picture(editor, "walk_8x1.png")
	(editor.get("_count") as SpinBox).value = 4
	(editor.get("_fps") as SpinBox).value = 15
	var menu: LineEdit = editor.get("_menu_name")
	menu.text = "Spinny"
	menu.text_changed.emit("Spinny")
	_check((editor.get("_frames") as Array).size() == 4 and _clip_entry(editor, "dance_spin") == {"file": "walk_8x1.png",
		"columns": 8, "rows": 1, "count": 4, "fps": 15.0, "name": "Spinny"}, "its picture, frames, speed and menu name can be set")

	_type_animation_name(editor, "wave")
	_pick_animation(editor, "dance_spin")
	var picture: OptionButton = editor.get("_picture")
	_check(picture.get_item_text(picture.selected) == "walk_8x1.png" and (editor.get("_count") as SpinBox).value == 4
		and (editor.get("_fps") as SpinBox).value == 15 and menu.text == "Spinny" and (editor.get("_frames") as Array).size() == 4,
		"switching back to an animation shows its own settings and frames")
	_pick_animation(editor, "dance_wave")
	_check(menu.text == "" and (editor.get("_count") as SpinBox).value == 0 and (editor.get("_frames") as Array).size() == 16,
		"and switching away shows the other's, with nothing left over")

	var new_name: LineEdit = editor.get("_new_name")
	_type_animation_name(editor, "Spin")
	_check(_picked_clip(editor) == "dance_spin" and (editor.get("_keys") as Array).count("dance_spin") == 1 and new_name.text == "Spin",
		"a name that is taken picks that animation, and leaves the name in the box to be changed")
	new_name.text = "hop"
	new_name.text_submitted.emit("hop")
	_check(_picked_clip(editor) == "dance_hop", "Enter in the name box adds the animation")
	(editor.get("_undo_button") as Button).pressed.emit()
	_check(not (editor.get("_keys") as Array).has("dance_hop") and (editor.get("_keys") as Array).has("dance_wave"),
		"Undo takes back the last change, and only that")

	if not _pick_animation(editor, "walk"):
		return
	(editor.get("_frame_ms") as SpinBox).value = 250
	_check(not (editor.get("_fps") as SpinBox).editable and not (editor.get("_same_time") as Button).disabled,
		"once frames have times of their own, frames per second (which they no longer use) cannot be changed")
	(editor.get("_same_time") as Button).pressed.emit()
	_check((editor.get("_fps") as SpinBox).editable and not _clip_entry(editor, "walk").has("durations"),
		"until every frame is given the same time again")

	if not _pick_animation(editor, "dance_wave"):
		return
	editor.call("_rename_clip", "Hello")
	_check(_picked_clip(editor) == "dance_hello" and not (editor.get("_keys") as Array).has("dance_wave"),
		"an animation can be renamed, and stays picked")
	editor.call("_rename_clip", "spin")
	_check((editor.get("_keys") as Array).has("dance_hello") and (editor.get("_status") as Label).text.contains("already"),
		"but not to a name another one has")
	(editor.get("_remove_button") as Button).pressed.emit()
	_check(not (editor.get("_keys") as Array).has("dance_hello") and _picked_clip(editor) == "dance_spin",
		"removing an animation picks the one after it in the list")


## Saving: the new animation is written, the editor stays where it was, and an animation that
## was removed stays removed (its pictures are put aside, never deleted).
func _check_saving_animations(editor: Node, folder: String) -> void:
	_press_save(editor)
	var clips: Dictionary = BuddyImporter.read_manifest(folder).get("clips", {})
	_check(clips.get("dance_spin", {}).get("file") == "walk_8x1.png" and clips.get("dance_spin", {}).get("name") == "Spinny",
		"Save writes the new animation into character.json")
	_check(_picked_clip(editor) == "dance_spin" and not editor.call("has_unsaved_changes")
		and not (editor.get("_unsaved") as Label).visible and (editor.get("_status") as Label).text.begins_with("Saved"),
		"after saving, the same animation is still picked, and the message says it was saved")
	_check(not (editor.get("_undo_button") as Button).disabled, "Undo still works after saving")

	if not _pick_animation(editor, "sleep"):
		return
	(editor.get("_remove_button") as Button).pressed.emit()
	if not _pick_animation(editor, "dance_groove"):
		return
	(editor.get("_remove_button") as Button).pressed.emit()
	_press_save(editor)
	_check(not (editor.get("_keys") as Array).has("sleep") and not FileAccess.file_exists(folder.path_join("sleep.png"))
		and FileAccess.file_exists(folder.path_join("_removed/sleep.png")),
		"a removed animation stays removed after saving: its picture is moved into _removed, not deleted")
	_check(FileAccess.file_exists(folder.path_join("dance_groove_8x2.png")) and (editor.get("_keys") as Array).has("dance_half_groove"),
		"a picture another animation still uses is never moved")
	var loaded: Variant = SpritePackLoader.load_pack("edited", folder)
	_check(loaded is SpriteCharacter and not (loaded as SpriteCharacter).clip_names().has("sleep")
		and not (loaded as SpriteCharacter).clip_names().has("dance_groove") and (loaded as SpriteCharacter).clip_names().has("dance_spin"),
		"and the app loads the buddy just as it was saved")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()


## Changes not saved yet: picking another buddy asks first (Cancel, Don't save, Save), the
## editor's own list is followed by the other tabs, and saving there does not jump back.
func _check_unsaved_changes(studio: Node, editor: Node, dest: String) -> void:
	var folder := dest.path_join("edit-me")
	var other := dest.path_join("other-one")
	if not _pick_animation(editor, "walk"):
		return
	(editor.get("_fps") as SpinBox).value = 30
	studio.call("select_id", "other-one")
	var question: ConfirmationDialog = editor.get("_question")
	_check(question != null and editor.get("_dir") == folder and (editor.get("_fps") as SpinBox).value == 30,
		"picking another buddy with changes not saved asks first, and changes nothing until it is answered")
	if question == null:
		return
	question.get_cancel_button().pressed.emit()
	_check((studio.call("selected") as CharacterLibrary.CharacterInfo).id == "edit-me" and editor.call("has_unsaved_changes")
		and (editor.get("_fps") as SpinBox).value == 30, "Cancel goes back to the buddy being edited, changes and all")
	studio.call("select_id", "other-one")
	(editor.get("_question") as ConfirmationDialog).custom_action.emit("discard")
	_check(editor.get("_dir") == other and BuddyImporter.read_manifest(folder)["clips"]["walk"]["fps"] == 12,
		"\"Don't save\" lets them go and opens the other buddy")
	studio.call("select_id", "edit-me")
	_pick_animation(editor, "walk")
	(editor.get("_fps") as SpinBox).value = 24
	studio.call("select_id", "other-one")
	_answer_save(editor)
	_check(editor.get("_dir") == other and BuddyImporter.read_manifest(folder)["clips"]["walk"]["fps"] == 24,
		"Save saves them, then opens the other buddy")
	var status: Label = editor.get("_status")
	_check(status.text.begins_with("Saved " + folder) and (studio.call("selected") as CharacterLibrary.CharacterInfo).id == "other-one",
		"and what saving said is still shown once the other buddy is open")
	studio.call("select_id", "edit-me")
	if _pick_animation(editor, "walk"):
		(editor.get("_start") as SpinBox).value = 40  # (walk_8x1.png has 8 cells: the app cannot load this)
		studio.call("select_id", "other-one")
		_answer_save(editor)
		_check(editor.get("_dir") == other and status.text.contains("Edit Me") and status.text.contains("cannot load it yet"),
			"so a buddy saved on the way to another that the app cannot load does not go unnoticed")
		studio.call("select_id", "edit-me")
		_pick_animation(editor, "walk")
		(editor.get("_start") as SpinBox).value = 0
		_press_save(editor)
		studio.call("select_id", "other-one")

	var list: OptionButton = editor.get("_character_list")
	var index := (editor.get("_folders") as Array).find(folder)
	list.select(index)
	list.item_selected.emit(index)
	_check((studio.call("selected") as CharacterLibrary.CharacterInfo).id == "edit-me",
		"a buddy picked in the editor's own list is picked in the Studio's other tabs too")
	(editor.get("_height") as SpinBox).value = 222
	_press_save(editor)
	_check(editor.get("_dir") == folder and BuddyImporter.read_manifest(folder)["height"] == 222,
		"so saving it does not jump back to the buddy picked before")


## Pictures added while there are changes not saved: a sheet for a new animation, several
## pictures as its frames, and a GIF. The changes are kept, and what was added is picked.
func _check_adding_pictures(editor: Node, folder: String) -> void:
	var template := "res://characters/_templates/image_pack"
	if not _pick_animation(editor, "walk") or not _in_scratch(editor):
		return
	(editor.get("_fps") as SpinBox).value = 7
	_type_animation_name(editor, "hop")
	editor.call("_add_pictures", PackedStringArray([template.path_join("fall_4x1.png")]), "dance_hop")
	_check(_picked_clip(editor) == "dance_hop" and _clip_entry(editor, "dance_hop").get("file") == "dance_hop_4x1.png"
		and (editor.get("_frames") as Array).size() == 4, "a new animation gets its picture from outside, with the grid in the picture's name")
	_check(_clip_entry(editor, "walk").get("fps") == 7.0 and editor.call("has_unsaved_changes"),
		"changes not saved yet are kept when pictures are added")

	_type_animation_name(editor, "wave")
	var frames := PackedStringArray()
	for i in range(3):
		frames.append(template.path_join("idle/%03d.png" % (3 - i)))
	editor.call("_add_pictures", frames, "dance_wave")
	_check(_picked_clip(editor) == "dance_wave" and _clip_entry(editor, "dance_wave") == {"folder": "dance_wave"}
		and (editor.get("_frames") as Array).size() == 3
		and SpritePackLoader.list_files(folder.path_join("dance_wave")) == PackedStringArray(["001.png", "002.png", "003.png"]),
		"several pictures become the frames of one animation, in the order of their names")

	editor.call("_add_pictures", PackedStringArray(["res://tests/fixtures/external_encoder.gif"]), "")
	_check(_picked_clip(editor) == "dance_external_encoder" and (editor.get("_frames") as Array).size() == 6,
		"a GIF becomes a new animation, and is picked")
	_press_save(editor)
	var clips: Dictionary = BuddyImporter.read_manifest(folder).get("clips", {})
	_check(clips.has("dance_hop") and clips.has("dance_wave") and clips.has("dance_external_encoder")
		and clips.get("walk", {}).get("fps") == 7.0, "and all of it is saved together")

	if not _pick_animation(editor, "dance_wave"):
		return
	editor.call("_add_pictures", frames, "dance_wave")
	_check(_clip_entry(editor, "dance_wave") == {"folder": "dance_wave_2"} and SpritePackLoader.list_files(folder.path_join("dance_wave")).size() == 3,
		"new frames for an animation go in a folder of their own: the old ones are never mixed in or deleted")
	(editor.get("_remove_button") as Button).pressed.emit()
	_press_save(editor)
	_check(not DirAccess.dir_exists_absolute(folder.path_join("dance_wave")) and not DirAccess.dir_exists_absolute(folder.path_join("dance_wave_2"))
		and DirAccess.dir_exists_absolute(folder.path_join("_removed/dance_wave")) and DirAccess.dir_exists_absolute(folder.path_join("_removed/dance_wave_2"))
		and not (editor.get("_keys") as Array).has("dance_wave") and not (editor.get("_keys") as Array).has("dance_wave_2"),
		"removing it puts both folders aside, so neither comes back as an animation")


## Pictures replaced by others that end up with the same name ("Replace this animation's
## pictures..." names the new one after the animation): the preview shows the new frames, with
## or without changes not saved, and an animation removed here comes back when a picture of its
## name is added again. Also: a new animation starts with the picture named after it, and Reload
## shows a problem it finds with the frames rather than the message from before.
func _check_same_names(studio: Node, editor: Node, folder: String) -> void:
	var pictures := SCRATCH.path_join("pictures")
	DirAccess.make_dir_recursive_absolute(pictures)
	var blue := pictures.path_join("blue_8x1.png")
	_gradient(8 * 70, 90, 3).save_png(blue)
	if not _pick_animation(editor, "walk") or not _in_scratch(editor):
		return
	(editor.get("_height") as SpinBox).value = 170
	editor.call("_add_pictures", PackedStringArray([blue]), "walk")
	_check(_clip_entry(editor, "walk").get("file") == "walk_8x1.png" and editor.get("_frame_size") == Vector2(70, 90)
		and (editor.get("_frames") as Array).size() == 8 and (editor.get("_height") as SpinBox).value == 170
		and editor.call("has_unsaved_changes"),
		"a picture replaced by one given the same name shows its new frames at once, and the changes not saved are kept")
	_press_save(editor)
	var renamed := pictures.path_join("walk_8x1.png")
	_gradient(8 * 50, 60, 5).save_png(renamed)
	var added := BuddyImporter.add_files(folder, PackedStringArray([renamed]))
	studio.call("refresh")
	_check(added.ok and editor.get("_frame_size") == Vector2(50, 60) and _picked_clip(editor) == "walk" and not editor.call("has_unsaved_changes"),
		"so does one replaced in the Buddies tab with nothing unsaved, once the Studio looks at the files again")

	if not _pick_animation(editor, "sit"):
		return
	_check((editor.get("_status") as Label).text.begins_with("sit: 1 frame of "), "a picture of one frame is said to be 1 frame")
	(editor.get("_remove_button") as Button).pressed.emit()
	_type_animation_name(editor, "Sit")
	_check(_picked_clip(editor) == "sit" and _clip_entry(editor, "sit").get("file") == "sit.png",
		"a new animation starts with the picture named after it, when there is one")
	(editor.get("_remove_button") as Button).pressed.emit()
	editor.call("_add_pictures", PackedStringArray(["res://characters/_templates/image_pack/sit.png"]), "")
	_check((editor.get("_keys") as Array).has("sit") and _picked_clip(editor) == "sit",
		"an animation removed here comes back when a picture of its name is added for it, even the very same picture")
	_press_save(editor)
	var loaded: Variant = SpritePackLoader.load_pack("again", folder)
	_check(FileAccess.file_exists(folder.path_join("sit.png")) and not FileAccess.file_exists(folder.path_join("_removed/sit.png"))
		and loaded is SpriteCharacter and (loaded as SpriteCharacter).clip_names().has("sit"),
		"and saving keeps that picture where the app finds it, rather than putting it aside")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()

	if not _pick_animation(editor, "walk"):
		return
	var walk := folder.path_join("walk_8x1.png")
	DirAccess.rename_absolute(walk, walk + ".away")
	studio.call("refresh")
	var status: Label = editor.get("_status")
	_check(status.text.contains("walk") and status.text.contains("not found"),
		"Reload shows a problem it finds with the frames, rather than the message from before")
	DirAccess.rename_absolute(walk + ".away", walk)
	studio.call("refresh")
	_check(not status.text.contains("not found") and (editor.get("_frames") as Array).size() == 8,
		"and stops showing it once the picture is back")


## A character.json written by hand that names its pictures in other ways ("frames/",
## "./dot.png"): the app does not find them a second time as animations of their own, and
## saving never puts aside a picture or folder an animation being saved uses.
func _check_odd_places(studio: Node, editor: Node, dest: String) -> void:
	_check(SpritePackLoader.place_key("./frames/") == "frames" and SpritePackLoader.place_key("sheets\\walk.png") == "sheets/walk.png",
		"places in character.json are compared as the system finds them (\"./frames/\" is the folder frames)")
	var odd := dest.path_join("odd-places")
	DirAccess.make_dir_recursive_absolute(odd.path_join("frames"))
	for i in range(3):
		_gradient(40, 50, i * 20).save_png(odd.path_join("frames/%03d.png" % (i + 1)))
	_gradient(40, 50, 7).save_png(odd.path_join("dot.png"))
	_gradient(40, 50, 9).save_png(odd.path_join("stand.png"))
	BuddyImporter.write_manifest(odd, {"name": "Odd Places", "clips": {
		"dance_stroll": {"folder": "frames/"}, "dance_dot": {"file": "./dot.png"}, "idle": {"file": "stand.png"}}})
	var described: Variant = SpritePackLoader.describe_pack(odd)
	_check(described is Dictionary and (described["sources"] as Dictionary).size() == 3
		and not (described["sources"] as Dictionary).has("dance_frames") and not (described["sources"] as Dictionary).has("dance_dot_2"),
		"a folder or picture named \"frames/\" or \"./dot.png\" in character.json is not found again as another animation")
	var nested := SCRATCH.path_join("nested-sheet")  # (not where the Studio looks for buddies)
	DirAccess.make_dir_recursive_absolute(nested.path_join("sheets"))
	_gradient(4 * 40, 50, 3).save_png(nested.path_join("sheets/walk_4x1.png"))
	_gradient(40, 50, 11).save_png(nested.path_join("idle.png"))
	BuddyImporter.write_manifest(nested, {"clips": {"walk": {"file": "sheets/walk_4x1.png"}}})
	var nested_found: Variant = SpritePackLoader.describe_pack(nested)
	_check(nested_found is Dictionary and (nested_found["sources"] as Dictionary).keys().size() == 2
		and (nested_found["sources"] as Dictionary).has("walk") and (nested_found["sources"] as Dictionary).has("idle"),
		"a folder holding a picture an animation uses (\"sheets/walk_4x1.png\") is not found again as an animation of its own")
	BuddyImporter._remove_tree(nested)
	var borrowed := SCRATCH.path_join("borrowed-frame")
	DirAccess.make_dir_recursive_absolute(borrowed.path_join("idle"))
	DirAccess.make_dir_recursive_absolute(borrowed.path_join("sheets"))
	for i in range(3):
		_gradient(40, 50, i * 30).save_png(borrowed.path_join("idle/f%d.png" % (i + 1)))
	_gradient(4 * 40, 50, 3).save_png(borrowed.path_join("sheets/walk_4x1.png"))
	_gradient(40, 50, 5).save_png(borrowed.path_join("sheets/fall.png"))
	BuddyImporter.write_manifest(borrowed, {"clips": {"sit": {"file": "idle/f2.png"},
		"walk": {"file": "./sheets/walk_4x1.png"}, "fall": {"file": "sheets/fall.png"}}})
	var with_borrowed: Variant = SpritePackLoader.describe_pack(borrowed)
	var found: Dictionary = with_borrowed["sources"] if with_borrowed is Dictionary else {}
	_check(found.has("sit") and found.has("idle") and (found["idle"] as SpritePackLoader.ClipSource).folder == "idle"
		and SpritePackLoader.count_frames(borrowed, found["idle"], with_borrowed["options"]) == 3,
		"a folder of frames the app finds by itself (idle/) is still found when another animation uses one picture in it (\"idle/f2.png\")")
	_check(found.size() == 4 and not found.has("dance_sheets"),
		"and a folder whose every picture an animation uses (\"./sheets/walk_4x1.png\", \"sheets/fall.png\") is not found a second time")
	BuddyImporter._remove_tree(borrowed)

	studio.call("refresh")
	studio.call("select_id", "odd-places")
	if editor.get("_dir") != odd or not _pick_animation(editor, "dance_dot"):
		_check(false, "the Animations tab opens the buddy written by hand")
		return
	(editor.get("_remove_button") as Button).pressed.emit()
	_press_save(editor)
	var status: Label = editor.get("_status")
	_check(DirAccess.dir_exists_absolute(odd.path_join("frames")) and FileAccess.file_exists(odd.path_join("_removed/dot.png"))
		and not FileAccess.file_exists(odd.path_join("dot.png")) and status.text.begins_with("Saved") and not status.text.contains("cannot load"),
		"saving puts aside the picture of the animation removed, and never the folder another one uses")

	# The case the app once made itself, when it found "frames/" a second time as "dance_frames":
	# with that one removed, the folder still belongs to the animation that names it.
	var base: Dictionary = editor.get("_base")
	var kept := base.duplicate(true)
	(base["clips"] as Dictionary)["dance_frames"] = {"folder": "frames"}
	var aside: PackedStringArray = editor.call("_left_behind", {"dance_stroll": {"folder": "./frames/"}, "idle": {"file": "stand.png"}})
	editor.set("_base", kept)
	_check(not aside.has("frames"), "a folder an animation being saved uses is never put aside, however its name is written")
	studio.call("select_id", "edit-me")


## No animations left, playing in a hidden tab, exporting before saving, a character.json with
## a mistake in it, the buddy being deleted, and closing the Studio or quitting the app.
func _check_editing_edge_cases(studio: Node, editor: Node, dest: String) -> void:
	var folder := dest.path_join("edit-me")
	var other := dest.path_join("other-one")
	if not _in_scratch(editor):
		return
	if editor.get("_dir") != folder:
		_check(false, "the editor is back on edit-me for the edge cases (it is on '%s')" % editor.get("_dir"))
		return
	for i in range(50):
		if (editor.get("_keys") as Array).is_empty():
			break
		(editor.get("_remove_button") as Button).pressed.emit()
	_check((editor.get("_picture") as OptionButton).disabled and not (editor.get("_columns") as SpinBox).editable
		and not (editor.get("_fps") as SpinBox).editable and (editor.get("_remove_button") as Button).disabled
		and (editor.get("_frame_label") as Label).text == Labels.text("editor.frame_of", {"frame": 0, "count": 0}),
		"with no animations left, nothing of the last one is shown or can be changed")
	_press_save(editor)
	_check(BuddyImporter.read_manifest(folder).get("clips", {}).has("walk") and (editor.get("_status") as Label).text.contains("at least one"),
		"and a buddy with no animations is not saved")
	_type_animation_name(editor, "first")
	_check(editor.get("_keys") == ["dance_first"] and not (editor.get("_picture") as OptionButton).disabled,
		"an animation can be added to a buddy that has none")
	studio.call("select_id", "other-one")
	(editor.get("_question") as ConfirmationDialog).custom_action.emit("discard")
	studio.call("select_id", "edit-me")

	if not _pick_animation(editor, "walk"):
		return
	editor.call("_toggle_play")
	studio.call("show_tab", "buddies")
	editor.call("_process", 1.0)
	var hidden_frame: int = editor.get("_frame")
	studio.call("show_tab", "animations")
	editor.call("_process", 0.2)
	_check(hidden_frame == 0 and editor.get("_frame") > 0, "an animation plays while the tab is shown, not while it is hidden")
	editor.call("_toggle_play")

	var frame_ms: SpinBox = editor.get("_frame_ms")
	var typing := frame_ms.get_line_edit()
	editor.call("_toggle_play")
	editor.call("_process", 0.3)
	var shown: int = editor.get("_frame")
	typing.grab_focus()
	editor.call("_process", 0.5)
	_check(typing.has_focus() and not editor.get("_playing") and shown > 0 and editor.get("_frame") == shown,
		"clicking into a frame's time stops the animation on the frame shown, so the time typed is that frame's")
	typing.text = "250"
	editor.call("_toggle_play")  # (played again while the box is still being typed in)
	editor.call("_process", 0.5)
	_check(typing.text == "250" and editor.get("_playing"), "and if it is played again, what is being typed in that box is not written over")
	editor.call("_toggle_play")
	typing.text = "%d" % frame_ms.value  # (so letting go of the box changes nothing)
	typing.release_focus()

	var asked := []
	editor.connect("export_requested", func(_f: String, clip: String) -> void: asked.append(clip))
	(editor.get("_fps") as SpinBox).value = 3
	(editor.get("_export_button") as Button).pressed.emit()
	_check(asked.is_empty() and (editor.get("_status") as Label).text.begins_with("Save first"),
		"exporting asks for the changes to be saved first, as the Export tab works from the saved files")
	(editor.get("_undo_button") as Button).pressed.emit()
	(editor.get("_export_button") as Button).pressed.emit()
	_check(asked == ["walk"] and not editor.call("has_unsaved_changes"), "and once nothing is left unsaved, it goes ahead")

	var broken := other.path_join(SpritePackLoader.MANIFEST_NAME)
	var text := FileAccess.get_file_as_string(broken).replace("\"clips\"", "\"clips\" oops")
	UserFiles.write_text(broken, text)
	studio.call("select_id", "other-one")
	_check(editor.get("_unreadable") and (editor.get("_save_button") as Button).disabled and (editor.get("_add_button") as Button).disabled
		and _in_scratch(editor) and not editor.call("_save") and FileAccess.get_file_as_string(broken) == text,
		"a character.json with a mistake in it is never saved over, and nothing can be changed until it is fixed")
	var added := BuddyImporter.add_files(other, PackedStringArray(["res://characters/_templates/image_pack/sit.png"]))
	_check(added.ok and FileAccess.get_file_as_string(broken + ".unreadable") == text,
		"adding pictures to such a buddy keeps the old file, as character.json.unreadable")
	var said_before := (editor.get("_status") as Label).text
	studio.call("refresh")
	var said_after := (editor.get("_status") as Label).text
	_check(editor.get("_dir") == other and not editor.get("_unreadable") and not (editor.get("_save_button") as Button).disabled
		and said_before.contains("not valid JSON") and said_after != said_before and not said_after.contains("not valid JSON"),
		"once character.json can be read again, Reload says nothing more about the mistake it had")

	studio.call("select_id", "edit-me")
	(editor.get("_height") as SpinBox).value = 333
	BuddyImporter._remove_tree(other)
	studio.call("refresh")
	_check(editor.get("_dir") == folder and editor.call("has_unsaved_changes") and (editor.get("_height") as SpinBox).value == 333,
		"deleting another buddy keeps the changes not saved in this one")

	var manifest := folder.path_join(SpritePackLoader.MANIFEST_NAME)
	var good := FileAccess.get_file_as_string(manifest)
	var typo := good.replace("\"clips\"", "\"clips\" oops")
	UserFiles.write_text(manifest, typo)
	studio.call("refresh")
	_check(editor.call("has_unsaved_changes") and (editor.get("_height") as SpinBox).value == 333 and (editor.get("_save_button") as Button).disabled
		and _in_scratch(editor) and not editor.call("_save") and FileAccess.get_file_as_string(manifest) == typo
		and (editor.get("_status") as Label).text.contains("mistake"),
		"when character.json gets a mistake in it on disk while there are changes here, they are kept, but it is not saved over")
	UserFiles.write_text(manifest, good)
	studio.call("refresh")
	_check(not (editor.get("_save_button") as Button).disabled and editor.call("has_unsaved_changes")
		and (editor.get("_height") as SpinBox).value == 333 and (editor.get("_status") as Label).text.contains("read again"),
		"and once it is fixed, they can be saved again")

	studio.call("select_id", "odd-places")
	var first: ConfirmationDialog = editor.get("_question")
	var shut := []
	studio.call("close_when_done", func() -> void: shut.append(true))
	var second: ConfirmationDialog = editor.get("_question")
	_check(first != null and second != null and second != first and not first.visible
		and (studio.call("selected") as CharacterLibrary.CharacterInfo).id == "edit-me",
		"a second question (closing the Studio while asked about another buddy) takes the place of the first, as if it was cancelled")
	if second != null:
		second.get_cancel_button().pressed.emit()
	_check(shut.is_empty() and editor.get("_dir") == folder and editor.call("has_unsaved_changes")
		and (studio.call("selected") as CharacterLibrary.CharacterInfo).id == "edit-me",
		"and after Cancel, the Studio and the editor are both still on the buddy being edited, changes and all")

	var app := BuddyDesktopApp.new()
	app.set("_studio", studio)
	app.quit()
	var quitting: ConfirmationDialog = editor.get("_question")
	_check(quitting != null, "quitting the app (from a mate's menu or the tray) asks first while Buddy Studio has changes not saved")
	if quitting != null:
		quitting.get_cancel_button().pressed.emit()
	_check(editor.call("has_unsaved_changes") and (editor.get("_height") as SpinBox).value == 333,
		"and Cancel keeps the app running, changes and all")
	app.set("_studio", null)
	app.free()

	var closed := []
	studio.call("close_when_done", func() -> void: closed.append(true))
	_check(closed.is_empty() and editor.get("_question") != null, "closing Buddy Studio with changes not saved asks first")
	(editor.get("_question") as ConfirmationDialog).custom_action.emit("discard")
	_check(closed == [true], "and closes once they are let go")
	BuddyImporter._remove_tree(folder)
	studio.call("refresh")
	_check(editor.get("_dir") != folder, "when the buddy being edited is deleted, the editor moves on")
	var picked: CharacterLibrary.CharacterInfo = studio.call("selected")
	_check(picked != null and picked.folder == editor.get("_dir"),
		"and the Studio's other tabs move on to the same buddy, not to the drawn one first in the list that the editor cannot show")


## Pictures touched up outside the app (same name, new pixels) while the Studio is open: Reload
## reads their frames again and keeps the changes not saved yet, "Not saved yet" and Undo (and
## the changes, when another animation was added on disk at the same time). Also: Reload does
## not put back what was said about frames that were read again, Save and Reload do not read the
## frames again when nothing changed, what character.json says besides what is edited here is
## kept when it is changed by hand, and a picture changed twice within one second is not taken
## for unchanged.
func _check_touched_up_pictures(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Touch Up", dest)
	var folder := dest.path_join("touch-up")
	studio.call("refresh")
	studio.call("select_id", "touch-up")
	if not made.ok or editor.get("_dir") != folder:
		_check(false, "the Animations tab opens the throwaway buddy to touch up (it is on '%s')" % editor.get("_dir"))
		return
	if not _pick_animation(editor, "walk") or not _in_scratch(editor):
		return
	(editor.get("_count") as SpinBox).value = 6
	(editor.get("_own_feet") as CheckBox).button_pressed = true
	(editor.get("_feet_x") as SpinBox).value = 42
	(editor.get("_frame_slider") as HSlider).value = 2
	(editor.get("_frame_ms") as SpinBox).value = 400
	var edited := _clip_entry(editor, "walk")
	var steps := (editor.get("_undo") as Array).size()
	var sheet := folder.path_join("walk_8x1.png")
	_touch_up(sheet, Color.RED)
	studio.call("refresh")
	_check(_clip_entry(editor, "walk") == edited and edited.get("count") == 6 and editor.call("has_unsaved_changes")
		and (editor.get("_unsaved") as Label).visible and (editor.get("_undo") as Array).size() == steps,
		"a picture touched up outside the app (same name, new pixels) keeps its animation's changes not saved (frames used, feet, a frame's time), \"Not saved yet\" and Undo after Reload")
	_check(_first_frame_pixel(editor).is_equal_approx(Color.RED) and (editor.get("_frames") as Array).size() == 6,
		"and its frames are read again, showing the new pixels")
	(editor.get("_undo_button") as Button).pressed.emit()
	var undone := _clip_entry(editor, "walk")
	_check(not undone.has("durations") and undone.get("count") == 6 and (undone.get("anchor", [0.0]) as Array)[0] == 42.0,
		"and Undo then takes back the last change made before it, and only that")
	var hop := SCRATCH.path_join("pictures/hop.png")
	DirAccess.make_dir_recursive_absolute(hop.get_base_dir())
	_gradient(60, 70, 13).save_png(hop)
	_touch_up(sheet, Color.GREEN)
	var hopped := BuddyImporter.add_files(folder, PackedStringArray([hop]))
	studio.call("refresh")
	var kept := _clip_entry(editor, "walk")
	_check(hopped.ok and (editor.get("_keys") as Array).has("dance_hop") and kept.get("count") == 6
		and (kept.get("anchor", [0.0]) as Array)[0] == 42.0 and editor.call("has_unsaved_changes")
		and _first_frame_pixel(editor).is_equal_approx(Color.GREEN),
		"and so are they when another animation was added on disk at the same time (in the Buddies tab, say)")
	(editor.get("_scale") as SpinBox).value = 1.5  # (a change for Undo to take back: that clears it)

	var status: Label = editor.get("_status")
	_pick_animation(editor, "walk")
	var said_before := status.text
	_gradient(8 * 50, 60, 5).save_png(sheet)
	studio.call("refresh")
	_check(said_before.ends_with("300 x 330 pixels") and editor.get("_frame_size") == Vector2(50, 60)
		and status.text == "walk: 6 frames of 50 x 60 pixels" and editor.call("has_unsaved_changes"),
		"Reload says how big the frames read again are, rather than putting back what it said about the old ones")

	var shown: Array = (editor.get("_frames") as Array).duplicate()
	_press_save(editor)
	studio.call("refresh")
	var now_shown: Array = editor.get("_frames")
	_check(not editor.call("has_unsaved_changes") and status.text.begins_with("Saved") and not shown.is_empty()
		and now_shown.size() == shown.size() and now_shown[0] == shown[0],
		"Save and Reload do not read the frames again when nothing changed (reading a big picture takes a while)")
	steps = (editor.get("_undo") as Array).size()
	_touch_up(sheet, Color.BLUE)
	studio.call("refresh")
	_check(_first_frame_pixel(editor).is_equal_approx(Color.BLUE) and not editor.call("has_unsaved_changes")
		and steps > 0 and (editor.get("_undo") as Array).size() == steps,
		"with nothing unsaved, a touched-up picture is read again too, and Undo still works")

	var manifest := BuddyImporter.read_manifest(folder)
	manifest["author"] = "Someone"
	manifest["tolerance"] = 40
	BuddyImporter.write_manifest(folder, manifest)
	studio.call("refresh")
	(editor.get("_height") as SpinBox).value = 199
	_press_save(editor)
	var saved := BuddyImporter.read_manifest(folder)
	_check(saved.get("author") == "Someone" and saved.get("tolerance") == 40 and saved.get("height") == 199,
		"a setting written into character.json by hand while the Studio is open is kept when it is saved")
	(editor.get("_height") as SpinBox).value = 201
	manifest = BuddyImporter.read_manifest(folder)
	manifest["author"] = "Someone Else"
	BuddyImporter.write_manifest(folder, manifest)
	studio.call("refresh")
	_press_save(editor)
	saved = BuddyImporter.read_manifest(folder)
	_check(saved.get("author") == "Someone Else" and saved.get("height") == 201,
		"and so is one written while there are changes not saved here")

	# File times are kept to the second: a file changed again within the second it was looked at
	# in, keeping its size, must not be taken for unchanged once that second is long gone.
	var same_size := SCRATCH.path_join("same_size.txt")
	var first := ""
	var at := -1
	for attempt in range(3):  # (until both are written within one second)
		UserFiles.write_text(same_size, "aaaa")
		first = editor.call("_content_of", same_size)
		at = FileAccess.get_modified_time(same_size)
		UserFiles.write_text(same_size, "bbbb")
		if FileAccess.get_modified_time(same_size) == at:
			break
	OS.delay_msec(maxi(0, int((at + 3.2 - Time.get_unix_time_from_system()) * 1000.0)))
	_check(FileAccess.get_modified_time(same_size) == at and editor.call("_content_of", same_size) != first,
		"a picture changed again within the second it was last looked at, keeping its size, is still seen to have changed")


## An animation renamed here (or removed, its picture given to another one), then its picture
## touched up outside the app and Reload: the old name does not come back, and the changes not
## saved, "Not saved yet" and Undo stay. One removed here whose picture no animation here uses
## still comes back when that picture changes.
func _check_renamed_then_touched_up(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Rename Me", dest)
	var folder := dest.path_join("rename-me")
	studio.call("refresh")
	studio.call("select_id", "rename-me")
	if not made.ok or editor.get("_dir") != folder:
		_check(false, "the Animations tab opens the throwaway buddy to rename in (it is on '%s')" % editor.get("_dir"))
		return
	if not _pick_animation(editor, "walk") or not _in_scratch(editor):
		return
	editor.call("_rename_clip", "stroll")
	(editor.get("_fps") as SpinBox).value = 10
	var steps := (editor.get("_undo") as Array).size()
	_touch_up(folder.path_join("walk_8x1.png"), Color.RED)
	studio.call("refresh")
	var keys: Array = editor.get("_keys")
	_check(keys.has("dance_stroll") and not keys.has("walk") and editor.call("has_unsaved_changes")
		and (editor.get("_undo") as Array).size() == steps and steps >= 2 and _clip_entry(editor, "dance_stroll").get("fps") == 10.0,
		"an animation renamed here, then its picture touched up outside the app: Reload does not bring back the old name, and keeps the changes and Undo")
	_check(_picked_clip(editor) == "dance_stroll" and _first_frame_pixel(editor).is_equal_approx(Color.RED),
		"and the renamed animation shows the touched-up pixels")
	_press_save(editor)
	var clips: Dictionary = BuddyImporter.read_manifest(folder).get("clips", {})
	var described: Variant = SpritePackLoader.describe_pack(folder)
	_check(clips.has("dance_stroll") and not clips.has("walk") and FileAccess.file_exists(folder.path_join("walk_8x1.png"))
		and described is Dictionary and not (described["sources"] as Dictionary).has("walk"),
		"and Save writes only the new name, keeping the picture where the renamed animation finds it")

	if not _pick_animation(editor, "sit"):
		return
	(editor.get("_remove_button") as Button).pressed.emit()
	_type_animation_name(editor, "perch")
	_choose_picture(editor, "sit.png")
	steps = (editor.get("_undo") as Array).size()
	_touch_up(folder.path_join("sit.png"), Color.GREEN)
	studio.call("refresh")
	keys = editor.get("_keys")
	_check(keys.has("dance_perch") and not keys.has("sit") and _clip_entry(editor, "dance_perch").get("file") == "sit.png"
		and editor.call("has_unsaved_changes") and (editor.get("_undo") as Array).size() == steps,
		"an animation removed here whose picture another one now uses does not come back when that picture is touched up")
	_touch_up(folder.path_join("sit.png"), Color.YELLOW)
	var meanwhile := BuddyImporter.read_manifest(folder)
	meanwhile["author"] = "Someone"
	BuddyImporter.write_manifest(folder, meanwhile)
	studio.call("refresh")
	keys = editor.get("_keys")
	_check(keys.has("dance_perch") and not keys.has("sit") and editor.call("has_unsaved_changes"),
		"nor when character.json was changed on disk at the same time (the changes here are merged with it then)")

	if not _pick_animation(editor, "sleep"):
		return
	(editor.get("_remove_button") as Button).pressed.emit()
	_touch_up(folder.path_join("sleep.png"), Color.BLUE)
	studio.call("refresh")
	keys = editor.get("_keys")
	_check(keys.has("sleep") and not keys.has("sit") and keys.has("dance_perch"),
		"but one removed here whose picture no animation here uses comes back when that picture changes (it was given it again)")
	_press_save(editor)
	clips = BuddyImporter.read_manifest(folder).get("clips", {})
	_check(clips.get("dance_perch", {}).get("file") == "sit.png" and not clips.has("sit") and clips.has("sleep")
		and FileAccess.file_exists(folder.path_join("sit.png")) and not FileAccess.file_exists(folder.path_join("_removed/sit.png")),
		"and Save writes it so, never putting aside the picture the new animation uses")


## character.json changed on disk while the Studio is open, and saved without pressing Reload
## first: what was written into it by hand is kept, and a mistake made in it is never saved over.
## Also: once it is fixed, Reload lets Save be used again even when Undo went back to nothing
## unsaved meanwhile.
func _check_changes_on_disk(studio: Node, editor: Node, dest: String) -> void:
	var folder := dest.path_join("rename-me")
	if editor.get("_dir") != folder or not _pick_animation(editor, "dance_perch") or not _in_scratch(editor):
		_check(false, "the editor is on rename-me with its animation dance_perch (it is on '%s')" % editor.get("_dir"))
		return
	(editor.get("_height") as SpinBox).value = 211
	(editor.get("_fps") as SpinBox).value = 9
	var by_hand := BuddyImporter.read_manifest(folder)
	by_hand["author"] = "Hand"
	by_hand["removeBackground"] = false
	(by_hand["clips"]["dance_stroll"] as Dictionary)["fps"] = 5
	BuddyImporter.write_manifest(folder, by_hand)
	_press_save(editor)
	var saved := BuddyImporter.read_manifest(folder)
	_check(saved.get("author") == "Hand" and saved.get("removeBackground") == false and saved.get("height") == 211
		and saved["clips"]["dance_stroll"].get("fps") == 5 and saved["clips"]["dance_perch"].get("fps") == 9
		and (editor.get("_status") as Label).text.begins_with("Saved"),
		"what was written into character.json by hand is kept when it is saved without pressing Reload first, and so are the changes here")

	var manifest := folder.path_join(SpritePackLoader.MANIFEST_NAME)
	var good := FileAccess.get_file_as_string(manifest)
	var typo := good.replace("\"clips\"", "\"clips\" oops")
	(editor.get("_height") as SpinBox).value = 212
	UserFiles.write_text(manifest, typo)
	_press_save(editor)
	_check(FileAccess.get_file_as_string(manifest) == typo and editor.call("has_unsaved_changes")
		and (editor.get("_height") as SpinBox).value == 212 and (editor.get("_save_button") as Button).disabled
		and (editor.get("_status") as Label).text.contains("mistake"),
		"a mistake made in character.json by hand is never saved over, even without pressing Reload first: the changes here are kept")

	UserFiles.write_text(manifest, good)
	studio.call("refresh")
	(editor.get("_undo_button") as Button).pressed.emit()  # (nothing unsaved now)

	var save: Button = editor.get("_save_button")
	(editor.get("_height") as SpinBox).value = 213
	UserFiles.write_text(manifest, typo)
	studio.call("refresh")
	var was_off: bool = save.disabled and editor.call("has_unsaved_changes")
	(editor.get("_undo_button") as Button).pressed.emit()
	UserFiles.write_text(manifest, good)
	studio.call("refresh")
	_check(was_off and not editor.call("has_unsaved_changes") and not save.disabled and save.tooltip_text == ""
		and not (editor.get("_add_pictures_button") as Button).disabled and (editor.get("_status") as Label).text.contains("read again"),
		"after Undo went back to nothing unsaved, Reload once character.json is fixed lets Save and Add pictures be used again, and says so")


## A folder of frames the app finds by itself, one of whose pictures another animation uses as a
## still pose: the editor finds it as the app does, keeps it when that picture is touched up after
## it was removed here, and saving with it removed puts aside only its other pictures, so it does
## not come back and the pose still loads. A folder whose only picture an animation used goes
## aside whole once that animation is removed.
func _check_borrowed_frames(studio: Node, editor: Node, dest: String) -> void:
	var folder := dest.path_join("borrowed-frame")
	DirAccess.make_dir_recursive_absolute(folder.path_join("idle"))
	DirAccess.make_dir_recursive_absolute(folder.path_join("sheets"))
	for i in range(3):
		_gradient(40, 50, i * 30).save_png(folder.path_join("idle/f%d.png" % (i + 1)))
	_gradient(4 * 40, 50, 3).save_png(folder.path_join("sheets/walk_4x1.png"))
	BuddyImporter.write_manifest(folder, {"name": "Borrowed Frame", "clips": {"sit": {"file": "idle/f2.png"},
		"walk": {"file": "sheets/walk_4x1.png"}}})
	studio.call("refresh")
	studio.call("select_id", "borrowed-frame")
	if editor.get("_dir") != folder or not _in_scratch(editor):
		_check(false, "the Animations tab opens the buddy with a borrowed frame (it is on '%s')" % editor.get("_dir"))
		return
	var used_pose: Dictionary = editor.call("_places_used", [{"file": "idle/f2.png"}])
	var used_sheet: Dictionary = editor.call("_places_used", [{"file": "sheets/walk_4x1.png"}])
	_check(editor.get("_keys") == ["idle", "sit", "walk"] and not used_pose.has("idle") and used_sheet.has("sheets"),
		"the editor finds a folder of frames as the app does: still there when one of its pictures is used elsewhere, not when all are")
	if _pick_animation(editor, "sit"):
		var picture: OptionButton = editor.get("_picture")
		_check(picture.selected >= 0 and picture.get_item_text(picture.selected) == "idle/f2.png",
			"the Picture list shows the picture an animation uses inside a folder (\"idle/f2.png\"), rather than nothing")
	if not _pick_animation(editor, "idle"):
		return
	(editor.get("_remove_button") as Button).pressed.emit()
	_touch_up(folder.path_join("idle/f2.png"), Color.RED)
	studio.call("refresh")
	_check(not (editor.get("_keys") as Array).has("idle") and editor.call("has_unsaved_changes"),
		"a folder of frames removed here stays removed when a picture in it another animation uses is touched up")
	_press_save(editor)
	studio.call("refresh")
	var loaded: Variant = SpritePackLoader.load_pack("borrowed", folder)
	_check(FileAccess.file_exists(folder.path_join("idle/f2.png")) and FileAccess.file_exists(folder.path_join("_removed/idle/f1.png"))
		and FileAccess.file_exists(folder.path_join("_removed/idle/f3.png")) and not FileAccess.file_exists(folder.path_join("idle/f1.png"))
		and not (editor.get("_keys") as Array).has("idle") and loaded is SpriteCharacter,
		"saving puts aside only its other pictures, so it does not come back, and the picture still used stays where its animation finds it")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()
	if not _pick_animation(editor, "walk"):
		return
	(editor.get("_remove_button") as Button).pressed.emit()
	_press_save(editor)
	studio.call("refresh")
	_check(DirAccess.dir_exists_absolute(folder.path_join("_removed/sheets")) and not DirAccess.dir_exists_absolute(folder.path_join("sheets"))
		and not (editor.get("_keys") as Array).has("dance_sheets"),
		"and a folder whose only picture an animation used is put aside whole once it is removed, so it does not come back as another")


## Adding a new animation and giving it pictures here: Undo can still take that back (and what
## came before), also when character.json was changed from outside meanwhile (that is taken in
## first, as Save does, and Undo does not take it back); a sheet whose name
## gives no grid gets a hint to set its columns and rows; a name the app reads as another one
## ("rest" is idle) says so.
func _check_adding_then_undo(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Undo Me", dest)
	var folder := dest.path_join("undo-me")
	studio.call("refresh")
	studio.call("select_id", "undo-me")
	if not made.ok or editor.get("_dir") != folder or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to add to (it is on '%s')" % editor.get("_dir"))
		return
	var template := "res://characters/_templates/image_pack"
	_type_animation_name(editor, "hop")
	var first_picture: String = _clip_entry(editor, "dance_hop").get("file", "")
	editor.call("_add_pictures", PackedStringArray([template.path_join("fall_4x1.png")]), "dance_hop")
	var undo: Button = editor.get("_undo_button")
	_check(_clip_entry(editor, "dance_hop").get("file") == "dance_hop_4x1.png" and not undo.disabled and (editor.get("_undo") as Array).size() == 2,
		"giving a new animation its pictures here keeps Undo: it can take that back, and adding the animation too")
	undo.pressed.emit()
	_check(_picked_clip(editor) == "dance_hop" and _clip_entry(editor, "dance_hop").get("file") == first_picture
		and editor.call("has_unsaved_changes") and (editor.get("_unsaved") as Label).visible,
		"Undo goes back to the picture it started with, as a change not saved yet (the files have the new picture)")
	undo.pressed.emit()
	_press_save(editor)
	var clips: Dictionary = BuddyImporter.read_manifest(folder).get("clips", {})
	var described: Variant = SpritePackLoader.describe_pack(folder)
	_check(not (editor.get("_keys") as Array).has("dance_hop") and not clips.has("dance_hop")
		and FileAccess.file_exists(folder.path_join("_removed/dance_hop_4x1.png")) and described is Dictionary
		and not (described["sources"] as Dictionary).has("dance_hop"),
		"and once adding the animation is taken back too and saved, it is gone, its new picture put aside")

	var by_hand := BuddyImporter.read_manifest(folder)
	by_hand["author"] = "Hand"
	BuddyImporter.write_manifest(folder, by_hand)
	_type_animation_name(editor, "skip")
	editor.call("_add_pictures", PackedStringArray([template.path_join("fall_4x1.png")]), "dance_skip")
	_check((editor.get("_undo") as Array).size() == 2 and BuddyImporter.read_manifest(folder).get("author") == "Hand"
		and (editor.get("_status") as Label).text.contains("changed outside"),
		"and when the buddy's files were changed from outside meanwhile, that is taken in first, as Save does: Undo is kept, the change outside stays, and it says so")

	var pictures := SCRATCH.path_join("pictures")
	DirAccess.make_dir_recursive_absolute(pictures)
	_gradient(8 * 40, 50, 9).save_png(pictures.path_join("strip.png"))
	editor.call("_add_pictures", PackedStringArray([pictures.path_join("strip.png")]), "dance_skip")
	var status: Label = editor.get("_status")
	var said_on_adding := status.text
	_pick_animation(editor, "idle")
	_pick_animation(editor, "dance_skip")
	_check((editor.get("_frames") as Array).size() == 1 and said_on_adding.contains("columns and rows") and status.text.contains("columns and rows"),
		"a sheet whose name gives no grid (strip.png) is shown as one frame, with a hint to set its columns and rows (on adding it, and when it is picked)")
	_type_animation_name(editor, "rest")
	_check(_picked_clip(editor) == "idle" and status.text.contains("\"rest\"") and status.text.contains("idle"),
		"a name the app reads as another (\"rest\" is idle) says so, rather than only that idle is taken")
	_press_save(editor)


## Adding pictures that take the place of a picture an earlier step uses: the old picture of an
## animation found by its file name (sleep.png, once sleep_4x1.png is added for sleep; walk_8x1.png,
## once Replace gives walk run_4x1.png), or one of the same name written over. Undo cannot go back
## to those steps then (going back would name a picture that is gone, and saving that would make a
## buddy the app cannot load), so it starts again from there, and says so.
func _check_undo_after_replacing(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Replace Me", dest)
	var folder := dest.path_join("replace-me")
	studio.call("refresh")
	studio.call("select_id", "replace-me")
	if not made.ok or editor.get("_dir") != folder or not _pick_animation(editor, "walk") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to replace pictures in (it is on '%s')" % editor.get("_dir"))
		return
	var pictures := SCRATCH.path_join("pictures")
	DirAccess.make_dir_recursive_absolute(pictures)
	_gradient(4 * 40, 50, 21).save_png(pictures.path_join("sleep_4x1.png"))
	_gradient(4 * 40, 50, 33).save_png(pictures.path_join("run_4x1.png"))
	(editor.get("_fps") as SpinBox).value = 9  # (so there is something for Undo to go back to)
	editor.call("_add_pictures", PackedStringArray([pictures.path_join("sleep_4x1.png")]), "")
	var undo: Button = editor.get("_undo_button")
	var status: Label = editor.get("_status")
	_check(not FileAccess.file_exists(folder.path_join("sleep.png")) and undo.disabled
		and status.text.contains("Undo cannot go back") and status.text.contains("sleep.png"),
		"adding sleep_4x1.png for sleep, found by its file name, takes the place of sleep.png, so Undo cannot go back to the steps that use it, and says so")
	if not undo.disabled:
		undo.pressed.emit()
	_press_save(editor)
	var loaded: Variant = SpritePackLoader.load_pack("replaced", folder)
	_check(loaded is SpriteCharacter and _clip_entry(editor, "walk").get("fps") == 9.0,
		"so the buddy saved after that loads, with the changes made before adding kept")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()

	var plain := dest.path_join("plain-walk")
	DirAccess.make_dir_recursive_absolute(plain)
	_gradient(40, 50, 5).save_png(plain.path_join("idle.png"))
	_gradient(8 * 40, 50, 7).save_png(plain.path_join("walk_8x1.png"))
	BuddyImporter.write_manifest(plain, {"name": "Plain Walk"})
	studio.call("refresh")
	studio.call("select_id", "plain-walk")
	if editor.get("_dir") != plain or not _pick_animation(editor, "walk") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the buddy whose walk is found by its file name (it is on '%s')" % editor.get("_dir"))
		return
	(editor.get("_fps") as SpinBox).value = 9
	editor.call("_add_pictures", PackedStringArray([pictures.path_join("run_4x1.png")]), "walk")
	_check(not FileAccess.file_exists(plain.path_join("walk_8x1.png")) and undo.disabled and status.text.contains("walk_8x1.png"),
		"so does Replace on an animation found by its file name (walk_8x1.png gives way to walk_4x1.png)")
	if not undo.disabled:
		undo.pressed.emit()
	_press_save(editor)
	loaded = SpritePackLoader.load_pack("replaced", plain)
	var walk: Dictionary = BuddyImporter.read_manifest(plain).get("clips", {}).get("walk", {})
	_check(loaded is SpriteCharacter and walk.get("file") == "walk_4x1.png" and walk.get("fps") == 9.0,
		"and saving then gives a buddy the app loads, its walk on the new picture with the speed set before")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()

	_type_animation_name(editor, "hop")
	editor.call("_add_pictures", PackedStringArray([pictures.path_join("run_4x1.png")]), "dance_hop")
	_check(_clip_entry(editor, "dance_hop").get("file") == "dance_hop_4x1.png" and not undo.disabled
		and status.text.begins_with("Added") and not status.text.contains("Undo cannot") and not status.text.contains("clash"),
		"but giving pictures to an animation just added here replaces nothing an earlier step uses: Undo stays, and that is no clash")
	var same_name := pictures.path_join("idle.png")
	_gradient(40, 50, 99).save_png(same_name)
	var old_idle := FileAccess.get_md5(plain.path_join("idle.png"))
	editor.call("_add_pictures", PackedStringArray([same_name]), "")
	_check(undo.disabled and status.text.contains("Undo cannot go back") and status.text.contains("idle.png"),
		"and adding a picture of the same name with other pixels (idle.png) clears Undo too: the old pixels cannot come back")
	_check(old_idle != "" and FileAccess.get_md5(plain.path_join("_removed/idle.png")) == old_idle
		and status.text.contains("The old idle.png was moved into _removed"),
		"though they are not lost: the old idle.png is moved into _removed, and Buddy Studio says so")
	_press_save(editor)
	var by_hand := BuddyImporter.read_manifest(plain)
	by_hand["author"] = "Hand"
	BuddyImporter.write_manifest(plain, by_hand)
	(editor.get("_height") as SpinBox).value = 160
	editor.call("_add_pictures", PackedStringArray([pictures.path_join("sleep_4x1.png")]), "")
	_check(not undo.disabled and status.text.contains("changed outside") and BuddyImporter.read_manifest(plain).get("author") == "Hand",
		"but adding pictures after the buddy's files were changed outside Buddy Studio keeps Undo (that is taken in first, as Save does), and says so")
	_press_save(editor)
	DirAccess.remove_absolute(plain.path_join("idle.png"))  # (taken away outside the app)
	studio.call("refresh")
	(editor.get("_height") as SpinBox).value = 170
	editor.call("_add_pictures", PackedStringArray([same_name]), "")
	_check(FileAccess.file_exists(plain.path_join("idle.png")) and not undo.disabled and not status.text.contains("Undo cannot"),
		"but putting back a picture that was missing replaces nothing: Undo stays")
	_press_save(editor)


## Replace gives only the animation picked new pictures. perch, added here and not saved yet,
## borrows sit.png; sit's pictures are replaced by one that would be called sit.png too: perch
## keeps the old one, and the new one gets a name of its own. Once saved, perch and sit share
## sit.png in the files, so a sit.png added with Add pictures takes the old one's place for both,
## and the animations here that show it now are named; the picture sit had before, which nothing
## uses then, goes into _removed, so the app does not take it for an animation of its own.
func _check_replacing_a_borrowed_picture(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Perch Borrow", dest)
	var folder := dest.path_join("perch-borrow")
	studio.call("refresh")
	studio.call("select_id", "perch-borrow")
	if not made.ok or editor.get("_dir") != folder or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to borrow a picture in (it is on '%s')" % editor.get("_dir"))
		return
	var pictures := SCRATCH.path_join("borrowed_sit")
	DirAccess.make_dir_recursive_absolute(pictures)
	var photo := pictures.path_join("photo.png")
	_gradient(60, 70, 110).save_png(photo)
	var old_sit := FileAccess.get_md5(folder.path_join("sit.png"))
	_type_animation_name(editor, "perch")
	_choose_picture(editor, "sit.png")
	if not _pick_animation(editor, "sit"):
		return
	var steps := (editor.get("_undo") as Array).size()
	editor.call("_add_pictures", PackedStringArray([photo]), "sit")
	var status: Label = editor.get("_status")
	_check(FileAccess.get_md5(folder.path_join("sit.png")) == old_sit and _clip_entry(editor, "dance_perch").get("file") == "sit.png"
		and _clip_entry(editor, "sit").get("file") == "sit_2.png" and FileAccess.get_md5(folder.path_join("sit_2.png")) == FileAccess.get_md5(photo)
		and status.text.contains("sit.png stays where it is") and (editor.get("_undo") as Array).size() == steps + 1,
		"Replace gives sit a new picture while perch, added here and not saved yet, borrows sit.png: perch keeps it, the new one is called sit_2.png, that is said, and Undo is kept")
	_press_save(editor)
	var loaded: Variant = SpritePackLoader.load_pack("perch-borrow", folder)
	var clips: Dictionary = BuddyImporter.read_manifest(folder).get("clips", {})
	_check(loaded is SpriteCharacter and (loaded as SpriteCharacter).has_clip("dance_perch") and clips.get("dance_perch", {}).get("file") == "sit.png"
		and clips.get("sit", {}).get("file") == "sit_2.png",
		"and the buddy saved so loads, perch on the old sit.png and sit on the new picture")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()

	var again := pictures.path_join("sit.png")
	_gradient(50, 60, 111).save_png(again)
	editor.call("_add_pictures", PackedStringArray([again]), "")
	_check(FileAccess.get_md5(folder.path_join("sit.png")) == FileAccess.get_md5(again) and FileAccess.get_md5(folder.path_join("_removed/sit.png")) == old_sit
		and status.text.contains("Also showing the new picture now: dance_perch (sit.png)"),
		"once saved, perch and sit share sit.png in the files: a sit.png added with Add pictures takes the old one's place for both (the old one goes into _removed), and it says that perch shows the new one too")
	var described: Variant = SpritePackLoader.describe_pack(folder)
	_check(not FileAccess.file_exists(folder.path_join("sit_2.png")) and FileAccess.get_md5(folder.path_join("_removed/sit_2.png")) == FileAccess.get_md5(photo)
		and described is Dictionary and not (described["sources"] as Dictionary).has("dance_sit_2") and not (editor.get("_keys") as Array).has("dance_sit_2"),
		"and sit_2.png, which sit used before and nothing uses now, is moved into _removed, so the app does not take it for an animation of its own")
	_press_save(editor)


## A hand on a fishing rod ("grip" in character.json, see docs/MAKING_CHARACTERS.md) is kept by the
## Animations tab whatever is done there: through an Undo, and when it is moved in character.json
## by hand while the tab has changes of its own (both used to lose it on Save).
func _check_saving_keeps_grips(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Grip Keeper", dest)
	var folder := dest.path_join("grip-keeper")
	var by_hand := BuddyImporter.read_manifest(folder)
	(by_hand["clips"]["walk"] as Dictionary)["grip"] = [30, 40]
	BuddyImporter.write_manifest(folder, by_hand)
	studio.call("refresh")
	studio.call("select_id", "grip-keeper")
	if not made.ok or editor.get("_dir") != folder or not _pick_animation(editor, "walk") or not _in_scratch(editor):
		_check(false, "the Animations tab opens a throwaway buddy with a hand on a rod (it is on '%s')" % editor.get("_dir"))
		return
	var held_at := func(x: float, y: float) -> bool:
		var grip: Variant = (BuddyImporter.read_manifest(folder)["clips"]["walk"] as Dictionary).get("grip")
		return grip is Array and (grip as Array).size() == 2 and is_equal_approx(float(grip[0]), x) and is_equal_approx(float(grip[1]), y)
	(editor.get("_count") as SpinBox).value = 5
	(editor.get("_undo_button") as Button).pressed.emit()
	(editor.get("_count") as SpinBox).value = 4
	_press_save(editor)
	_check(held_at.call(30.0, 40.0), "Buddy Studio keeps a clip's hand on a fishing rod (\"grip\") through a change, an Undo and a Save")
	(editor.get("_count") as SpinBox).value = 3
	var edited := BuddyImporter.read_manifest(folder)
	(edited["clips"]["walk"] as Dictionary)["grip"] = [31, 41]
	BuddyImporter.write_manifest(folder, edited)
	_press_save(editor)
	_check(held_at.call(31.0, 41.0) and int((BuddyImporter.read_manifest(folder)["clips"]["walk"] as Dictionary).get("count", 0)) == 3,
		"and a hand moved in character.json by hand while the tab had changes of its own is kept on Save, with those changes")


## character.json changed by hand while there are changes here, then Save without Reload: what
## each side changed is put together, part by part, Undo is kept and takes back only the changes
## made here; and where they clash (a removed animation whose entry was changed on disk, the same
## part changed on both sides), nothing is saved and it says what clashes. Reload list then takes
## the file in and says what it settled.
func _check_saving_over_hand_edits(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Hand Merge", dest)
	var folder := dest.path_join("hand-merge")
	studio.call("refresh")
	studio.call("select_id", "hand-merge")
	if not made.ok or editor.get("_dir") != folder or not _pick_animation(editor, "walk") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to edit by hand (it is on '%s')" % editor.get("_dir"))
		return
	(editor.get("_count") as SpinBox).value = 6
	(editor.get("_own_feet") as CheckBox).button_pressed = true
	(editor.get("_feet_x") as SpinBox).value = 42
	(editor.get("_frame_slider") as HSlider).value = 2
	(editor.get("_frame_ms") as SpinBox).value = 400
	var by_hand := BuddyImporter.read_manifest(folder)
	(by_hand["clips"]["walk"] as Dictionary)["name"] = "Walking"
	(by_hand["clips"]["walk"] as Dictionary)["fps"] = 10  # (no clash: the frames have times of their own here)
	BuddyImporter.write_manifest(folder, by_hand)
	_press_save(editor)
	var walk: Dictionary = BuddyImporter.read_manifest(folder)["clips"]["walk"]
	var times: Array = walk.get("durations", [])
	_check(walk.get("name") == "Walking" and walk.get("count") == 6 and times.size() == 6 and times[2] == 400
		and (walk.get("anchor", [0]) as Array)[0] == 42 and (editor.get("_status") as Label).text.begins_with("Saved"),
		"unsaved frame times, frames used and feet on walk, and walk's name and speed changed in character.json by hand: Save without Reload keeps the name with the changes here")
	var said := (editor.get("_status") as Label).text
	_check(not walk.has("fps") and said.contains("except walk's speed") and said.contains("times of their own"),
		"and it says that the speed set by hand is not used, as walk's frames have times of their own here (those are saved instead)")
	var undo: Button = editor.get("_undo_button")
	var steps := (editor.get("_undo") as Array).size()
	undo.pressed.emit()
	var undone := _clip_entry(editor, "walk")
	_check(steps >= 4 and undone.get("name") == "Walking" and undone.get("fps") == 10.0 and not undone.has("durations")
		and undone.get("count") == 6 and editor.call("has_unsaved_changes"),
		"and Undo is kept: it takes back the last change made here (the frame's time), not what was changed by hand")
	undo.pressed.emit()  # (the feet, still not saved)

	var manifest := folder.path_join(SpritePackLoader.MANIFEST_NAME)
	if not _pick_animation(editor, "fall"):
		return
	(editor.get("_remove_button") as Button).pressed.emit()
	by_hand = BuddyImporter.read_manifest(folder)
	(by_hand["clips"]["fall"] as Dictionary)["fps"] = 5
	BuddyImporter.write_manifest(folder, by_hand)
	var written := FileAccess.get_file_as_string(manifest)
	_press_save(editor)
	var status: Label = editor.get("_status")
	_check(FileAccess.get_file_as_string(manifest) == written and not (editor.get("_keys") as Array).has("fall")
		and editor.call("has_unsaved_changes") and status.text.begins_with("Not saved") and status.text.contains("fall: removed here"),
		"an animation removed here whose entry was changed on disk does not come back silently: Save saves nothing, and says it clashes")
	studio.call("refresh")
	_check((editor.get("_keys") as Array).has("fall") and _clip_entry(editor, "fall").get("fps") == 5.0
		and status.text.contains("settled") and status.text.contains("fall"),
		"Reload list then brings it back as the file has it, and says so")

	if not _pick_animation(editor, "walk"):
		return
	(editor.get("_menu_name") as LineEdit).text = "Amble"
	(editor.get("_menu_name") as LineEdit).text_changed.emit("Amble")
	(editor.get("_height") as SpinBox).value = 190
	by_hand = BuddyImporter.read_manifest(folder)
	(by_hand["clips"]["walk"] as Dictionary)["name"] = "Saunter"
	by_hand["height"] = 180
	BuddyImporter.write_manifest(folder, by_hand)
	written = FileAccess.get_file_as_string(manifest)
	_press_save(editor)
	_check(FileAccess.get_file_as_string(manifest) == written and _clip_entry(editor, "walk").get("name") == "Amble"
		and (editor.get("_height") as SpinBox).value == 190 and status.text.contains("walk: name in the menu")
		and status.text.contains("height"),
		"nor is anything saved when the same thing was changed on both sides (an animation's name, the buddy's height): it says which")
	undo.pressed.emit()
	undo.pressed.emit()
	_press_save(editor)
	var saved := BuddyImporter.read_manifest(folder)
	_check(saved.get("height") == 180 and saved["clips"]["walk"].get("name") == "Saunter" and status.text.begins_with("Saved"),
		"and once those changes are taken back here, Save goes ahead with the file's")

	if not _pick_animation(editor, "walk"):
		return
	(editor.get("_scale") as SpinBox).value = 2  # (a step that changes walk's size...)
	(editor.get("_height") as SpinBox).value = 175
	(editor.get("_scale") as SpinBox).value = 1  # (...and one that sets it back, so walk's size is unchanged here)
	by_hand = BuddyImporter.read_manifest(folder)
	(by_hand["clips"]["walk"] as Dictionary)["scale"] = 1.5
	BuddyImporter.write_manifest(folder, by_hand)
	_press_save(editor)
	var kept := (editor.get("_undo") as Array).size()
	undo.pressed.emit()
	_check(kept >= 3 and BuddyImporter.read_manifest(folder)["clips"]["walk"].get("scale") == 1.5 and _clip_entry(editor, "walk").get("scale") == 1.5
		and (editor.get("_height") as SpinBox).value == 175,
		"going back to an earlier step that changed what the file changed since (walk's size) keeps the file's: Undo takes back only changes made here")
	undo.pressed.emit()
	undo.pressed.emit()
	_press_save(editor)

	if not _pick_animation(editor, "dance_groove"):
		return
	(editor.get("_frame_ms") as SpinBox).value = 300
	by_hand = BuddyImporter.read_manifest(folder)
	by_hand["clips"]["dance_groove"] = {"file": "dance_star_jump_6x1.png", "name": "Groove"}
	BuddyImporter.write_manifest(folder, by_hand)
	written = FileAccess.get_file_as_string(manifest)
	_press_save(editor)
	_check(FileAccess.get_file_as_string(manifest) == written and _clip_entry(editor, "dance_groove").has("durations")
		and status.text.contains("dance_groove: given another picture on disk"),
		"nor when an animation was given another picture by hand while its frame times were changed here (they were for the old one)")
	undo.pressed.emit()
	_press_save(editor)
	if not _pick_animation(editor, "drag"):
		return
	(editor.get("_scale") as SpinBox).value = 1.3
	DirAccess.remove_absolute(folder.path_join("drag.png"))
	by_hand = BuddyImporter.read_manifest(folder)
	(by_hand["clips"] as Dictionary).erase("drag")
	BuddyImporter.write_manifest(folder, by_hand)
	written = FileAccess.get_file_as_string(manifest)
	_press_save(editor)
	_check(FileAccess.get_file_as_string(manifest) == written and _clip_entry(editor, "drag").get("scale") == 1.3
		and status.text.contains("drag: changed here, but gone from the files"),
		"nor when an animation changed here was taken out of the files meanwhile (saving it would name a picture that is gone)")
	undo.pressed.emit()
	_press_save(editor)


## Adding pictures never deletes one an animation here uses. sleep renamed doze here, then
## sleep_4x1.png added for a new sleep: sleep.png stays where it is (doze uses it, though the
## files do not say so yet), the buddy saved loads, and Undo across it stays safe. Pictures
## added some other way (the inbox), which knows nothing of the changes here, move sleep.png
## aside into _removed instead, and the Animations tab then says plainly that doze has no
## picture now.
func _check_adding_keeps_pictures(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Doze Me", dest)
	var folder := dest.path_join("doze-me")
	studio.call("refresh")
	studio.call("select_id", "doze-me")
	if not made.ok or editor.get("_dir") != folder or not _pick_animation(editor, "sleep") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to rename sleep in (it is on '%s')" % editor.get("_dir"))
		return
	var pictures := SCRATCH.path_join("pictures")
	DirAccess.make_dir_recursive_absolute(pictures)
	var new_sleep := pictures.path_join("sleep_4x1.png")
	_gradient(4 * 40, 50, 41).save_png(new_sleep)
	editor.call("_rename_clip", "doze")
	editor.call("_add_pictures", PackedStringArray([new_sleep]), "")
	var undo: Button = editor.get("_undo_button")
	_check(FileAccess.file_exists(folder.path_join("sleep.png")) and _clip_entry(editor, "dance_doze").get("file") == "sleep.png"
		and _clip_entry(editor, "sleep").get("file") == "sleep_4x1.png" and not undo.disabled,
		"sleep renamed doze here, then sleep_4x1.png added for a new sleep: sleep.png stays where it is, as doze still uses it, and Undo is kept")
	_press_save(editor)
	var loaded: Variant = SpritePackLoader.load_pack("doze", folder)
	_check(loaded is SpriteCharacter and (loaded as SpriteCharacter).has_clip("dance_doze")
		and (loaded as SpriteCharacter).get_clip("sleep").frames(true).frame_count() == 4,
		"and the buddy saved then loads, doze on the old picture and sleep on the new one")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()
	undo.pressed.emit()
	undo.pressed.emit()
	_press_save(editor)
	loaded = SpritePackLoader.load_pack("doze", folder)
	_check(loaded is SpriteCharacter and not (loaded as SpriteCharacter).has_clip("dance_doze")
		and (loaded as SpriteCharacter).get_clip("sleep").frames(true).frame_count() == 1,
		"and going back before both with Undo, then saving, gives a buddy that loads too, its sleep on sleep.png again")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()

	var other := BuddyImporter.create("Inbox Doze", dest)
	var other_folder := dest.path_join("inbox-doze")
	studio.call("refresh")
	studio.call("select_id", "inbox-doze")
	if not other.ok or editor.get("_dir") != other_folder or not _pick_animation(editor, "sleep") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to add to from outside (it is on '%s')" % editor.get("_dir"))
		return
	var old_sleep := FileAccess.get_md5(other_folder.path_join("sleep.png"))
	editor.call("_rename_clip", "doze")
	var asked: PackedStringArray = studio.call("pictures_in_use", other_folder, PackedStringArray([new_sleep]))
	_check(asked.has("sleep.png") and (studio.call("pictures_in_use", folder, PackedStringArray([new_sleep])) as PackedStringArray).is_empty(),
		"Buddy Studio tells its Buddies tab which pictures doze, renamed here, still uses, so Add sprites there leaves sleep.png too (only for the buddy being edited)")
	var outside := BuddyImporter.add_files(other_folder, PackedStringArray([new_sleep]))
	_check(outside.ok and not FileAccess.file_exists(other_folder.path_join("sleep.png"))
		and FileAccess.get_md5(other_folder.path_join("_removed/sleep.png")) == old_sleep and "\n".join(outside.notes).contains("_removed"),
		"pictures added another way (the inbox, say) move the old sleep.png aside into _removed, rather than deleting it, and say so")
	studio.call("refresh")
	var status: Label = editor.get("_status")
	_check(status.text.contains("No picture now for dance_doze (sleep.png)") and status.text.contains("_removed"),
		"and the Animations tab then says plainly that doze, renamed here, has no picture now, and where it went")
	if _pick_animation(editor, "dance_doze"):
		_choose_picture(editor, "sleep_4x1.png")
	_press_save(editor)
	loaded = SpritePackLoader.load_pack("doze", other_folder)
	_check(loaded is SpriteCharacter and (loaded as SpriteCharacter).has_clip("dance_doze")
		and FileAccess.get_md5(other_folder.path_join("_removed/sleep.png")) == old_sleep,
		"and once doze is given another picture, the buddy saved loads, the old sleep.png still kept in _removed")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()

	_gradient(40, 50, 45).save_png(other_folder.path_join("wave.png"))  # (dropped into the folder: found by its name)
	studio.call("refresh")
	_gradient(4 * 40, 50, 43).save_png(pictures.path_join("wave_4x1.png"))
	_gradient(4 * 40, 50, 44).save_png(pictures.path_join("nod_4x1.png"))
	_type_animation_name(editor, "perch")
	_choose_picture(editor, "wave.png")
	BuddyImporter.add_files(other_folder, PackedStringArray([pictures.path_join("wave_4x1.png")]))  # (the inbox again)
	editor.call("_add_pictures", PackedStringArray([pictures.path_join("nod_4x1.png")]), "")
	_check(status.text.contains("No picture now for dance_perch (wave.png)") and (editor.get("_keys") as Array).has("dance_nod"),
		"Add pictures here says so too, when an animation added here borrows a picture that pictures added another way moved aside meanwhile")
	if _pick_animation(editor, "dance_perch"):
		_choose_picture(editor, "wave_4x1.png")
	_press_save(editor)


## Add pictures after the buddy's files were changed outside Buddy Studio takes that in first,
## as Save does. On a clash nothing is added, and what to do (press Reload list first) comes
## before the list of clashes, so it shows on the one line the message has. Otherwise Undo is
## kept, and takes back only changes made here. A picture dropped into the folder is a change to
## the buddy's files, and is called that, not a change to character.json.
func _check_adding_over_hand_edits(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Hand Add", dest)
	var folder := dest.path_join("hand-add")
	studio.call("refresh")
	studio.call("select_id", "hand-add")
	if not made.ok or editor.get("_dir") != folder or not _pick_animation(editor, "walk") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to add to over a hand edit (it is on '%s')" % editor.get("_dir"))
		return
	var pictures := SCRATCH.path_join("pictures")
	DirAccess.make_dir_recursive_absolute(pictures)
	_gradient(4 * 40, 50, 71).save_png(pictures.path_join("hop_4x1.png"))
	_gradient(4 * 40, 50, 72).save_png(pictures.path_join("bounce_4x1.png"))
	(editor.get("_frame_slider") as HSlider).value = 2
	(editor.get("_frame_ms") as SpinBox).value = 400
	var by_hand := BuddyImporter.read_manifest(folder)
	(by_hand["clips"]["walk"] as Dictionary)["durations"] = [100, 100, 100, 100, 100, 100, 100, 100]
	BuddyImporter.write_manifest(folder, by_hand)
	var manifest := folder.path_join(SpritePackLoader.MANIFEST_NAME)
	var written := FileAccess.get_file_as_string(manifest)
	var steps := (editor.get("_undo") as Array).size()
	editor.call("_add_pictures", PackedStringArray([pictures.path_join("hop_4x1.png")]), "")
	var status: Label = editor.get("_status")
	var times: Array = _clip_entry(editor, "walk").get("durations", [])
	_check(not FileAccess.file_exists(folder.path_join("hop_4x1.png")) and FileAccess.get_file_as_string(manifest) == written
		and times.size() == 8 and times[2] == 400 and (editor.get("_undo") as Array).size() == steps
		and status.text.begins_with("Nothing added") and status.text.contains("walk: frame times changed both"),
		"Add pictures over a hand edit that clashes with the changes here (walk's frame times) adds nothing, and keeps the frame times set here")
	_check(status.text.find("Reload list") >= 0 and status.text.find("Reload list") < status.text.find("walk: frame times"),
		"and what to do (press Reload list first) is said before the clashes, so it shows on the message's one line")

	var undo: Button = editor.get("_undo_button")
	undo.pressed.emit()  # (the frame's time: walk is as it was here again, so nothing clashes)
	(editor.get("_height") as SpinBox).value = 175
	editor.call("_add_pictures", PackedStringArray([pictures.path_join("hop_4x1.png")]), "")
	times = _clip_entry(editor, "walk").get("durations", [])
	_check((editor.get("_keys") as Array).has("dance_hop") and times.size() == 8 and times[2] == 100
		and (editor.get("_undo") as Array).size() == 2 and status.text.contains("The buddy's files were changed outside"),
		"with no clash, it adds them, taking in the hand edit first (walk's frame times from the file); Undo is kept, and it says so")
	undo.pressed.emit()
	undo.pressed.emit()
	times = _clip_entry(editor, "walk").get("durations", [])
	_check((editor.get("_height") as SpinBox).value == 150 and times.size() == 8 and times[2] == 100,
		"and Undo takes back only the changes made here (the height), not what was changed by hand")
	_press_save(editor)

	_gradient(40, 50, 5).save_png(folder.path_join("wave.png"))  # (dropped into the folder in a file manager)
	(editor.get("_height") as SpinBox).value = 180
	editor.call("_add_pictures", PackedStringArray([pictures.path_join("bounce_4x1.png")]), "")
	_check(status.text.contains("The buddy's files were changed outside") and not status.text.contains("character.json was changed")
		and (editor.get("_undo") as Array).size() == 2,
		"a picture dropped into the folder meanwhile is called a change to the buddy's files, not to character.json, and Undo is kept then too")
	_press_save(editor)


## How the frames are laid out on a sheet (columns, rows, first cell, frames used) is one part
## when changes on disk are put together with the changes here: 4 columns here and a first cell
## of 5 on disk would make a buddy that does not load, so Save refuses that as a clash. And
## what was just saved does not look changed on disk because a number does not come back from
## character.json exactly as it was (a size of 1.4): Buddy Studio's look at the files after
## saving keeps Undo.
func _check_merging_layouts_and_sizes(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Lay Out", dest)
	var folder := dest.path_join("lay-out")
	studio.call("refresh")
	studio.call("select_id", "lay-out")
	if not made.ok or editor.get("_dir") != folder or not _pick_animation(editor, "walk") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to lay out frames in (it is on '%s')" % editor.get("_dir"))
		return
	(editor.get("_columns") as SpinBox).value = 4
	var by_hand := BuddyImporter.read_manifest(folder)
	(by_hand["clips"]["walk"] as Dictionary)["start"] = 5
	(by_hand["clips"]["walk"] as Dictionary)["count"] = 3
	BuddyImporter.write_manifest(folder, by_hand)
	var manifest := folder.path_join(SpritePackLoader.MANIFEST_NAME)
	var written := FileAccess.get_file_as_string(manifest)
	_press_save(editor)
	var status: Label = editor.get("_status")
	_check(FileAccess.get_file_as_string(manifest) == written and _clip_entry(editor, "walk").get("columns") == 4
		and status.text.begins_with("Not saved") and status.text.contains("walk: frames changed both"),
		"columns changed here and the first cell and frames used changed on disk are one layout changed on both sides: Save refuses, rather than write a walk that does not load")
	_check(status.text.find("Undo yours") >= 0 and status.text.find("Undo yours") < status.text.find("walk: frames"),
		"and what to do is said before the clashes")
	(editor.get("_undo_button") as Button).pressed.emit()
	_press_save(editor)  # (the columns taken back here, Save goes ahead with the file's layout)

	if not _pick_animation(editor, "walk"):
		return
	(editor.get("_fps") as SpinBox).value = 9
	(editor.get("_scale") as SpinBox).value = 1.4
	_press_save(editor)
	_check((editor.get("_undo") as Array).size() >= 2 and not editor.call("has_unsaved_changes"),
		"a size of 1.4, which character.json gives back as a slightly different number, does not make the files look changed after saving: Undo is kept")
	_press_save(editor)

	if not _pick_animation(editor, "walk"):
		return
	(editor.get("_frame_ms") as SpinBox).value = 250
	by_hand = BuddyImporter.read_manifest(folder)
	(by_hand["clips"]["walk"] as Dictionary)["fps"] = 6
	BuddyImporter.write_manifest(folder, by_hand)
	studio.call("refresh")
	var times: Array = _clip_entry(editor, "walk").get("durations", [])
	_check(times.size() == 3 and times[0] == 250 and status.text.contains("walk's speed from the files"),
		"Reload list says too that a speed changed by hand is not used while walk's frames have times of their own here")
	_press_save(editor)


## Frame times and feet only fit the frames as they were laid out when they were set. walk's
## first frame and frames used changed by hand while a frame's time was set here would put the
## pause meant for the third frame on another one, so Save refuses that as a clash, and Reload
## list takes walk's frames and their times from the file. The other way round (frames used
## changed here, frame times set by hand) is a clash too.
func _check_layouts_against_times(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Times Layout", dest)
	var folder := dest.path_join("times-layout")
	studio.call("refresh")
	studio.call("select_id", "times-layout")
	if not made.ok or editor.get("_dir") != folder or not _pick_animation(editor, "walk") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to set frame times in (it is on '%s')" % editor.get("_dir"))
		return
	(editor.get("_frame_slider") as HSlider).value = 2
	(editor.get("_frame_ms") as SpinBox).value = 400
	var by_hand := BuddyImporter.read_manifest(folder)
	(by_hand["clips"]["walk"] as Dictionary)["start"] = 4
	(by_hand["clips"]["walk"] as Dictionary)["count"] = 4
	BuddyImporter.write_manifest(folder, by_hand)
	var manifest := folder.path_join(SpritePackLoader.MANIFEST_NAME)
	var written := FileAccess.get_file_as_string(manifest)
	_press_save(editor)
	var status: Label = editor.get("_status")
	_check(FileAccess.get_file_as_string(manifest) == written and (_clip_entry(editor, "walk").get("durations", []) as Array).size() == 8
		and status.text.begins_with("Not saved") and status.text.contains("walk: its frames were laid out anew on disk"),
		"a frame time set here, and walk's first frame and frames used changed by hand: Save refuses, rather than put the pause meant for the third frame on another one")
	studio.call("refresh")
	var walk := _clip_entry(editor, "walk")
	_check(walk.get("start") == 4 and walk.get("count") == 4 and not walk.has("durations") and status.text.contains("settled")
		and status.text.contains("laid out anew"),
		"Reload list then takes walk's frames, and their times, from the file, and says so")
	_press_save(editor)

	if not _pick_animation(editor, "walk"):
		return
	(editor.get("_count") as SpinBox).value = 2
	by_hand = BuddyImporter.read_manifest(folder)
	(by_hand["clips"]["walk"] as Dictionary)["durations"] = [100, 300, 100, 100]
	BuddyImporter.write_manifest(folder, by_hand)
	written = FileAccess.get_file_as_string(manifest)
	_press_save(editor)
	_check(FileAccess.get_file_as_string(manifest) == written and _clip_entry(editor, "walk").get("count") == 2
		and status.text.begins_with("Not saved") and status.text.contains("walk: its frames were laid out anew here"),
		"and so is changing the frames used here while frame times were set by hand")
	(editor.get("_undo_button") as Button).pressed.emit()
	_press_save(editor)

	# The feet are one point in a frame's own pixels: they fit other frames used, not other cells.
	var feet_made := BuddyImporter.create("Feet Fit", dest)
	var feet_folder := dest.path_join("feet-fit")
	studio.call("refresh")
	studio.call("select_id", "feet-fit")
	if not feet_made.ok or editor.get("_dir") != feet_folder or not _pick_animation(editor, "walk") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to set the feet in (it is on '%s')" % editor.get("_dir"))
		return
	(editor.get("_own_feet") as CheckBox).button_pressed = true
	(editor.get("_feet_x") as SpinBox).value = 120
	(editor.get("_feet_y") as SpinBox).value = 300
	by_hand = BuddyImporter.read_manifest(feet_folder)
	(by_hand["clips"]["walk"] as Dictionary)["count"] = 6
	BuddyImporter.write_manifest(feet_folder, by_hand)
	_press_save(editor)
	var saved_walk: Dictionary = BuddyImporter.read_manifest(feet_folder)["clips"]["walk"]
	_check(status.text.begins_with("Saved") and saved_walk.get("count") == 6 and saved_walk.get("anchor") == [120.0, 300.0],
		"feet set here, and walk's frames used changed by hand: the feet, a point in a frame's own pixels, still fit, so Save keeps both")
	(editor.get("_feet_x") as SpinBox).value = 110
	by_hand = BuddyImporter.read_manifest(feet_folder)
	(by_hand["clips"]["walk"] as Dictionary)["columns"] = 4
	(by_hand["clips"]["walk"] as Dictionary)["rows"] = 2
	BuddyImporter.write_manifest(feet_folder, by_hand)
	written = FileAccess.get_file_as_string(feet_folder.path_join(SpritePackLoader.MANIFEST_NAME))
	_press_save(editor)
	_check(FileAccess.get_file_as_string(feet_folder.path_join(SpritePackLoader.MANIFEST_NAME)) == written
		and status.text.begins_with("Not saved") and status.text.contains("walk: its frames were laid out anew on disk, while their feet changed here"),
		"but feet set here while walk's columns and rows changed by hand are a clash: the cells are another size now")
	(editor.get("_undo_button") as Button).pressed.emit()
	_press_save(editor)


## Pictures added to the buddy being edited from Buddy Studio's other tabs (Add sprites in the
## Buddies tab, a picture the AI tab drew) are taken in by the Animations tab the way its own Add
## pictures takes them. sleep renamed doze here, then a sleep_4x1.png added there: doze keeps
## sleep.png, that is no clash, and Undo is kept, so it can take back adding it and the rename.
func _check_adding_from_other_tabs(studio: Node, editor: Node, dest: String) -> void:
	var made := BuddyImporter.create("Tab Doze", dest)
	var folder := dest.path_join("tab-doze")
	studio.call("refresh")
	studio.call("select_id", "tab-doze")
	if not made.ok or editor.get("_dir") != folder or not _pick_animation(editor, "sleep") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to rename sleep in (it is on '%s')" % editor.get("_dir"))
		return
	var pictures := SCRATCH.path_join("pictures")
	DirAccess.make_dir_recursive_absolute(pictures)
	var new_sleep := pictures.path_join("sleep_4x1.png")
	_gradient(4 * 40, 50, 101).save_png(new_sleep)
	(editor.get("_fps") as SpinBox).value = 7
	editor.call("_rename_clip", "doze")
	var steps := (editor.get("_undo") as Array).size()
	var buddies: Node = studio.call("tab", "buddies")
	buddies.call("_add_sprites", folder, PackedStringArray([pictures.path_join("not_there/sleep_4x1.png")]))
	var done := _finish_jobs(studio)
	_check(done and not (editor.get("_keys") as Array).has("sleep") and (editor.get("_keys") as Array).has("dance_doze")
		and (editor.get("_undo") as Array).size() == steps and _message_box_saying(studio, "File not found"),
		"an Add sprites that fails (its sleep_4x1.png is not there) changes nothing here: sleep, renamed doze, does not come back, and Undo is as it was")
	buddies.call("_add_sprites", folder, PackedStringArray([new_sleep]))
	done = _finish_jobs(studio)
	var status: Label = editor.get("_status")
	_check(done and FileAccess.file_exists(folder.path_join("sleep.png")) and _clip_entry(editor, "dance_doze").get("file") == "sleep.png"
		and _clip_entry(editor, "sleep").get("file") == "sleep_4x1.png" and not status.text.contains("clash"),
		"sleep renamed doze here, then sleep_4x1.png added in the Buddies tab: doze keeps sleep.png, sleep gets the new sheet, and that is no clash")
	_check((editor.get("_undo") as Array).size() == steps + 1 and editor.call("has_unsaved_changes"),
		"and Undo is kept, with a step more: before the picture was added")
	var undo: Button = editor.get("_undo_button")
	undo.pressed.emit()  # (adding it)
	undo.pressed.emit()  # (the rename)
	_check(not (editor.get("_keys") as Array).has("dance_doze") and _clip_entry(editor, "sleep").get("file") == "sleep.png"
		and _clip_entry(editor, "sleep").get("fps") == 7.0,
		"Undo then takes back adding it and the rename, and keeps the speed set before")
	_press_save(editor)
	var loaded: Variant = SpritePackLoader.load_pack("tab-doze", folder)
	_check(loaded is SpriteCharacter and (loaded as SpriteCharacter).get_clip("sleep").frames(true).frame_count() == 1,
		"and the buddy saved so loads, its sleep on sleep.png again")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()

	var aside_made := BuddyImporter.create("Tab Aside", dest)
	var aside_folder := dest.path_join("tab-aside")
	studio.call("refresh")
	studio.call("select_id", "tab-aside")
	if not aside_made.ok or editor.get("_dir") != aside_folder or not _pick_animation(editor, "sleep") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to add to in the Buddies tab (it is on '%s')" % editor.get("_dir"))
		return
	(editor.get("_fps") as SpinBox).value = 5  # (a step that uses sleep.png)
	buddies.call("_add_sprites", aside_folder, PackedStringArray([new_sleep]))
	done = _finish_jobs(studio)
	_check(done and FileAccess.file_exists(aside_folder.path_join("_removed/sleep.png")) and (editor.get("_undo") as Array).is_empty()
		and status.text.contains("Undo cannot go back") and status.text.contains("sleep.png")
		and _clip_entry(editor, "sleep").get("file") == "sleep_4x1.png" and _clip_entry(editor, "sleep").get("fps") == 5.0,
		"but when a picture added there moves aside one an earlier step uses (sleep.png), Undo starts again from there, and says so; the speed set here stays")
	_check(_message_box_saying(studio, "sleep.png was moved into _removed"),
		"and Buddy Studio shows what adding did, as a picture was moved into _removed: where it went is not only in the log")
	_press_save(editor)
	if not _pick_animation(editor, "walk"):
		return
	(editor.get("_fps") as SpinBox).value = 9
	var by_hand := BuddyImporter.read_manifest(aside_folder)
	by_hand["author"] = "Hand"
	BuddyImporter.write_manifest(aside_folder, by_hand)
	_gradient(4 * 40, 50, 102).save_png(pictures.path_join("hop_4x1.png"))
	buddies.call("_add_sprites", aside_folder, PackedStringArray([pictures.path_join("hop_4x1.png")]))
	done = _finish_jobs(studio)
	_check(done and (editor.get("_keys") as Array).has("dance_hop") and (editor.get("_undo") as Array).is_empty()
		and status.text.contains("changed in other ways too") and _clip_entry(editor, "walk").get("fps") == 9.0,
		"and so it does, and says so, when the buddy's files were changed in other ways too (character.json by hand), which Undo could not take back")
	_press_save(editor)

	var ai_made := BuddyImporter.create("Ai Doze", dest)
	var ai_folder := dest.path_join("ai-doze")
	studio.call("refresh")
	studio.call("select_id", "ai-doze")
	if not ai_made.ok or editor.get("_dir") != ai_folder or not _pick_animation(editor, "sleep") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to draw a picture for (it is on '%s')" % editor.get("_dir"))
		return
	editor.call("_rename_clip", "doze")
	steps = (editor.get("_undo") as Array).size()
	var ai: Node = studio.call("tab", "ai")
	ai.call("_add_to_buddy", _gradient(4 * 40, 50, 103), "sleep_4x1.png")
	_check(FileAccess.file_exists(ai_folder.path_join("sleep.png")) and not FileAccess.file_exists(ai_folder.path_join("_removed/sleep.png"))
		and _clip_entry(editor, "dance_doze").get("file") == "sleep.png" and not status.text.contains("No picture now")
		and (editor.get("_undo") as Array).size() == steps + 1,
		"a sleep_4x1.png the AI tab draws leaves sleep.png where it is too, as doze, renamed here, still uses it; and Undo is kept")
	_press_save(editor)
	loaded = SpritePackLoader.load_pack("ai-doze", ai_folder)
	_check(loaded is SpriteCharacter and (loaded as SpriteCharacter).has_clip("dance_doze")
		and (loaded as SpriteCharacter).get_clip("sleep").frames(true).frame_count() == 4,
		"and the buddy saved then loads, doze on the old picture and sleep on the one drawn")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()
	var first_sheet: String = ai.call("_keep_to_one_side", _gradient(80, 60, 104), "reference.png", true)
	var first_sum := FileAccess.get_md5(first_sheet)
	var second_sheet: String = ai.call("_keep_to_one_side", _gradient(80, 60, 105), "reference.png", true)
	_check(first_sheet.begins_with(ai_folder.path_join("_ai")) and second_sheet != first_sheet and FileAccess.file_exists(second_sheet)
		and FileAccess.get_md5(first_sheet) == first_sum,
		"a second reference sheet the AI tab draws gets a name of its own in _ai: the first one is not written over")


## Pictures added in the Buddies tab keep or clear Undo just as Add pictures here does. A buddy
## whose character.json gives no name, or that has none at all, is named after its folder by
## adding them: that is part of adding them, not a change Undo cannot take back, and the name box
## (which shows the folder's name then) gives it no name of its own when another box is changed,
## so that is no clash either. After a Save, a picture of the same name with other pixels clears
## Undo, and says so, as a step that used the old pixels cannot come back.
func _check_adding_from_other_tabs_as_here(studio: Node, editor: Node, dest: String) -> void:
	var pictures := SCRATCH.path_join("other_tabs")
	DirAccess.make_dir_recursive_absolute(pictures)
	var new_sleep := pictures.path_join("sleep_4x1.png")
	_gradient(4 * 40, 50, 108).save_png(new_sleep)
	var buddies: Node = studio.call("tab", "buddies")
	var status: Label = editor.get("_status")
	for case: Array in [["Tab Nameless", "no name in its character.json"], ["Tab Bare", "no character.json at all"]]:
		var made := BuddyImporter.create(case[0], dest)
		var folder := made.folder
		if case[0] == "Tab Bare":
			DirAccess.remove_absolute(folder.path_join(SpritePackLoader.MANIFEST_NAME))
		else:
			var unnamed := BuddyImporter.read_manifest(folder)
			unnamed.erase("name")
			BuddyImporter.write_manifest(folder, unnamed)
		studio.call("refresh")
		studio.call("select_id", made.id)
		if not made.ok or editor.get("_dir") != folder or not _pick_animation(editor, "sleep") or not _in_scratch(editor):
			_check(false, "the Animations tab opens the throwaway buddy with %s (it is on '%s')" % [case[1], editor.get("_dir")])
			return
		(editor.get("_fps") as SpinBox).value = 7
		editor.call("_rename_clip", "doze")
		var steps := (editor.get("_undo") as Array).size()
		buddies.call("_add_sprites", folder, PackedStringArray([new_sleep]))
		var done := _finish_jobs(studio)
		_check(done and BuddyImporter.read_manifest(folder).get("name") == case[0] and (editor.get("_undo") as Array).size() == steps + 1
			and not status.text.contains("changed in other ways") and not status.text.contains("clash")
			and _clip_entry(editor, "dance_doze").get("file") == "sleep.png" and _clip_entry(editor, "sleep").get("file") == "sleep_4x1.png",
			"a buddy with %s: sleep's speed set and sleep renamed doze here, then sleep_4x1.png added in the Buddies tab (which names the buddy): Undo is kept with a step more, as with Add pictures here, and nothing is called a clash" % case[1])
		_message_box_saying(studio, "")
		_press_save(editor)

	var same := BuddyImporter.create("Tab Same", dest)
	studio.call("refresh")
	studio.call("select_id", "tab-same")
	if not same.ok or editor.get("_dir") != same.folder or not _pick_animation(editor, "walk") or not _in_scratch(editor):
		_check(false, "the Animations tab opens the throwaway buddy to add a picture of the same name to (it is on '%s')" % editor.get("_dir"))
		return
	(editor.get("_fps") as SpinBox).value = 9
	_press_save(editor)
	var old_walk := FileAccess.get_md5(same.folder.path_join("walk_8x1.png"))
	var walk := pictures.path_join("walk_8x1.png")
	_gradient(8 * 40, 50, 109).save_png(walk)
	var steps_saved := (editor.get("_undo") as Array).size()
	buddies.call("_add_sprites", same.folder, PackedStringArray([walk]))
	var added := _finish_jobs(studio)
	_check(added and steps_saved > 0 and (editor.get("_undo") as Array).is_empty() and status.text.contains("Undo cannot go back")
		and status.text.contains("walk_8x1.png") and FileAccess.get_md5(same.folder.path_join("_removed/walk_8x1.png")) == old_walk,
		"after a Save, a walk_8x1.png with other pixels added in the Buddies tab clears Undo, as Add pictures here does, and says so: a step that used the old pixels cannot come back")
	_message_box_saying(studio, "")
	_press_save(editor)


## A buddy with no name in its character.json, given one here (not saved yet), then given a
## picture with Add pictures here or with Add sprites in the Buddies tab: adding it names the
## buddy after its folder on disk (see _check_adding_from_other_tabs_as_here), which is no clash
## with the name typed here. Nothing is called a clash, the name typed stays in its box, and Save
## writes it.
func _check_typed_name_then_adding(studio: Node, editor: Node, dest: String) -> void:
	var hop := SCRATCH.path_join("typed_name/hop_4x1.png")
	DirAccess.make_dir_recursive_absolute(hop.get_base_dir())
	_gradient(4 * 40, 50, 122).save_png(hop)
	var buddies: Node = studio.call("tab", "buddies")
	var status: Label = editor.get("_status")
	var name_edit: LineEdit = editor.get("_name_edit")
	for tab: String in ["Animations", "Buddies"]:
		var made := BuddyImporter.create("Typed %s" % tab, dest)
		var unnamed := BuddyImporter.read_manifest(made.folder)
		unnamed.erase("name")
		BuddyImporter.write_manifest(made.folder, unnamed)
		studio.call("refresh")
		studio.call("select_id", made.id)
		if not made.ok or editor.get("_dir") != made.folder or not _in_scratch(editor):
			_check(false, "the Animations tab opens the throwaway buddy with no name to type one for (it is on '%s')" % editor.get("_dir"))
			return
		name_edit.text = "Pip the Brave"
		name_edit.text_changed.emit(name_edit.text)
		if tab == "Animations":
			editor.call("_add_pictures", PackedStringArray([hop]), "")
		else:
			buddies.call("_add_sprites", made.folder, PackedStringArray([hop]))
			_finish_jobs(studio)
		var said := status.text
		var typed := name_edit.text
		_message_box_saying(studio, "")
		_press_save(editor)
		_check(FileAccess.file_exists(made.folder.path_join("hop_4x1.png")) and not said.contains("clash") and typed == "Pip the Brave"
			and BuddyImporter.read_manifest(made.folder).get("name") == "Pip the Brave",
			"a buddy with no name, given one here (not saved yet), then a picture in the %s tab, which names the buddy after its folder on disk: that is no clash with the name typed here; the typed name stays, and Save writes it" % tab)


## True if [param studio] shows a message box whose text has [param text] in it. The message
## boxes it shows are closed.
func _message_box_saying(studio: Node, text: String) -> bool:
	var found := false
	for child in studio.get_children():
		if child is AcceptDialog and not child is ConfirmationDialog:
			found = found or (child as AcceptDialog).dialog_text.contains(text)
			child.free()
	return found


## Waits for the background jobs [param studio] is running (an add in the Buddies tab, say), and
## hands their results back as it would between frames. False if they took too long.
func _finish_jobs(studio: Node) -> bool:
	var jobs: BackgroundJobs = studio.get("jobs")
	var waited := 0
	while jobs.busy() and waited < 1000:
		OS.delay_msec(10)
		waited += 1
		jobs._process(0.0)
	return not jobs.busy()


## The importer itself never deletes a picture. When a new picture takes the place of an
## animation's old one (an unlisted sleep.png, once sleep_4x1.png is added; a folder of frames,
## once a sheet of its name is added), the old one is moved into the buddy's _removed folder,
## under a name of its own if one of that name is there already. One that changes not saved yet
## still use stays where it is, and character.json then says which picture the animation uses.
## Updating a buddy from a folder of the same name (as the inbox does) moves it aside too.
func _check_adding_never_deletes(dest: String) -> void:
	var made := BuddyImporter.create("Keep All", dest)
	var folder := dest.path_join("keep-all")
	if not made.ok:
		_check(false, "the throwaway buddy to add pictures to is made: %s" % made.summary())
		return
	DirAccess.make_dir_recursive_absolute(folder.path_join("wave"))
	_gradient(40, 50, 3).save_png(folder.path_join("wave/1.png"))
	_gradient(40, 50, 4).save_png(folder.path_join("wave/2.png"))
	var before := _pictures_in(folder)
	var pictures := SCRATCH.path_join("pictures")
	DirAccess.make_dir_recursive_absolute(pictures)
	_gradient(4 * 40, 50, 51).save_png(pictures.path_join("sleep_4x1.png"))
	_gradient(4 * 40, 50, 52).save_png(pictures.path_join("wave_4x1.png"))
	_gradient(2 * 40, 50, 53).save_png(pictures.path_join("sleep_2x1.png"))
	var added := BuddyImporter.add_files(folder, PackedStringArray([pictures.path_join("sleep_4x1.png"), pictures.path_join("wave_4x1.png")]))
	var after := _pictures_in(folder)
	var all_kept := not before.is_empty()
	for place: String in before.keys():
		if after.get(place) != before[place] and after.get("_removed/" + place) != before[place]:
			all_kept = false
	_check(added.ok and all_kept and not FileAccess.file_exists(folder.path_join("sleep.png")) and not DirAccess.dir_exists_absolute(folder.path_join("wave"))
		and "\n".join(added.notes).contains("sleep.png was moved into _removed") and "\n".join(added.notes).contains("wave was moved into _removed"),
		"adding pictures deletes nothing: the old sleep.png and the folder of frames wave/ that new sheets take the place of are moved into _removed, and it says so")
	var loaded: Variant = SpritePackLoader.load_pack("keep-all", folder)
	_check(loaded is SpriteCharacter and (loaded as SpriteCharacter).get_clip("sleep").frames(true).frame_count() == 4
		and (loaded as SpriteCharacter).get_clip("dance_wave").frames(true).frame_count() == 4,
		"and the buddy loads with the new sheets, not the old pictures")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()

	_gradient(40, 50, 61).save_png(folder.path_join("sleep.png"))  # (put back by hand, say)
	var put_back := FileAccess.get_md5(folder.path_join("sleep.png"))
	BuddyImporter.add_files(folder, PackedStringArray([pictures.path_join("sleep_4x1.png")]))
	_check(FileAccess.get_md5(folder.path_join("_removed/sleep.png")) == before["sleep.png"]
		and FileAccess.get_md5(folder.path_join("_removed/sleep (2).png")) == put_back,
		"a second sleep.png moved aside gets a name of its own there, so the first is not written over")

	var kept := BuddyImporter.add_files(folder, PackedStringArray([pictures.path_join("sleep_2x1.png")]), "", PackedStringArray(["sleep_4x1.png"]))
	loaded = SpritePackLoader.load_pack("keep-all", folder)
	_check(kept.ok and FileAccess.file_exists(folder.path_join("sleep_4x1.png"))
		and BuddyImporter.read_manifest(folder)["clips"].get("sleep", {}).get("file") == "sleep_2x1.png"
		and loaded is SpriteCharacter and (loaded as SpriteCharacter).get_clip("sleep").frames(true).frame_count() == 2,
		"a picture that changes not saved yet still use stays where it is, and character.json says which picture sleep uses now")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()

	var update := SCRATCH.path_join("update/keep-all")
	DirAccess.make_dir_recursive_absolute(update)
	_gradient(4 * 40, 50, 81).save_png(update.path_join("drag_4x1.png"))
	var updated := BuddyImporter.import_folder(update, dest, BuddyImporter.Mode.UPDATE)
	_check(updated.size() == 1 and updated[0].ok and not FileAccess.file_exists(folder.path_join("drag.png"))
		and FileAccess.get_md5(folder.path_join("_removed/drag.png")) == before["drag.png"],
		"updating a buddy from a folder of the same name (as the inbox does) moves the old drag.png aside too")

	var borrow := dest.path_join("borrow-frame")
	DirAccess.make_dir_recursive_absolute(borrow.path_join("idle"))
	for i in range(3):
		_gradient(40, 50, 20 + i).save_png(borrow.path_join("idle/f%d.png" % (i + 1)))
	_gradient(40, 50, 30).save_png(borrow.path_join("sleep.png"))
	BuddyImporter.write_manifest(borrow, {"name": "Borrow Frame", "clips": {"sit": {"file": "idle/f2.png"}, "dance_nap": {"file": "./sleep.png"}}})
	_gradient(4 * 40, 50, 11).save_png(pictures.path_join("idle_4x1.png"))
	var borrowed := BuddyImporter.add_files(borrow, PackedStringArray([pictures.path_join("idle_4x1.png"), pictures.path_join("sleep_4x1.png")]))
	loaded = SpritePackLoader.load_pack("borrow-frame", borrow)
	_check(borrowed.ok and FileAccess.file_exists(borrow.path_join("idle/f2.png")) and FileAccess.file_exists(borrow.path_join("sleep.png"))
		and loaded is SpriteCharacter and (loaded as SpriteCharacter).get_clip("idle").frames(true).frame_count() == 4
		and (loaded as SpriteCharacter).has_clip("dance_nap") and (loaded as SpriteCharacter).get_clip("sleep").frames(true).frame_count() == 4,
		"a folder of frames another animation borrows a frame of (idle/f2.png), and a picture character.json names in another way (./sleep.png), stay where they are when new sheets are added for idle and sleep")
	if loaded is SpriteCharacter:
		(loaded as SpriteCharacter).close()


## Nor does the importer write over a file: one that a new file of the same name (with other
## bytes) takes the place of is moved into _removed first, and that is said. Replace gives walk
## run_8x1.png, which is named walk_8x1.png then; sit.png is added again with other pixels; a GIF
## is added again (its sheet and its original); and a buddy is updated from a folder of the same
## name, as the inbox does (a sheet, and one frame of a folder of frames). The same bytes again
## move nothing.
func _check_adding_never_writes_over(dest: String) -> void:
	var made := BuddyImporter.create("Same Names", dest)
	var folder := dest.path_join("same-names")
	if not made.ok:
		_check(false, "the throwaway buddy to add pictures of the same names to is made: %s" % made.summary())
		return
	var pictures := SCRATCH.path_join("same_names")
	DirAccess.make_dir_recursive_absolute(pictures.path_join("one"))
	DirAccess.make_dir_recursive_absolute(pictures.path_join("two"))
	var old_walk := FileAccess.get_md5(folder.path_join("walk_8x1.png"))
	var run := pictures.path_join("run_8x1.png")
	_gradient(8 * 40, 50, 91).save_png(run)
	var replaced := BuddyImporter.add_files(folder, PackedStringArray([run]), "walk")
	_check(replaced.ok and FileAccess.get_md5(folder.path_join("walk_8x1.png")) == FileAccess.get_md5(run)
		and FileAccess.get_md5(folder.path_join("_removed/walk_8x1.png")) == old_walk and replaced.set_aside.has("walk_8x1.png")
		and "\n".join(replaced.notes).contains("The old walk_8x1.png was moved into _removed"),
		"Replace gives walk run_8x1.png, named walk_8x1.png then: the old walk_8x1.png is moved into _removed, not written over, and it says so")

	var old_sit := FileAccess.get_md5(folder.path_join("sit.png"))
	var sit := pictures.path_join("sit.png")
	_gradient(40, 50, 92).save_png(sit)
	var first := BuddyImporter.add_files(folder, PackedStringArray([sit]))
	var again := BuddyImporter.add_files(folder, PackedStringArray([sit]))
	_check(first.ok and again.ok and FileAccess.get_md5(folder.path_join("_removed/sit.png")) == old_sit
		and FileAccess.get_md5(folder.path_join("sit.png")) == FileAccess.get_md5(sit) and again.set_aside.is_empty()
		and not FileAccess.file_exists(folder.path_join("_removed/sit (2).png")),
		"adding sit.png again with other pixels moves the old one into _removed too; adding the same picture once more moves nothing")

	var gif_one := pictures.path_join("one/wave.gif")
	var gif_two := pictures.path_join("two/wave.gif")
	var frames_one: Array[Image] = [_gradient(40, 30, 0), _gradient(40, 30, 90)]
	var frames_two: Array[Image] = [_gradient(40, 30, 50), _gradient(40, 30, 140)]
	for pair: Array in [[gif_one, frames_one], [gif_two, frames_two]]:
		var out := FileAccess.open(pair[0], FileAccess.WRITE)
		out.store_buffer(GifEncoder.encode(pair[1], PackedFloat64Array([0.1, 0.25])))
		out.close()
	var sheet := folder.path_join("dance_wave_2x1.png")
	var original := folder.path_join("_originals/wave.gif")
	BuddyImporter.add_files(folder, PackedStringArray([gif_one]))
	var first_sheet := FileAccess.get_md5(sheet)
	var same_gif := BuddyImporter.add_files(folder, PackedStringArray([gif_one]))
	var other_gif := BuddyImporter.add_files(folder, PackedStringArray([gif_two]))
	_check(same_gif.ok and same_gif.set_aside.is_empty() and other_gif.ok and FileAccess.get_md5(folder.path_join("_removed/dance_wave_2x1.png")) == first_sheet
		and FileAccess.get_md5(folder.path_join("_removed/_originals/wave.gif")) == FileAccess.get_md5(gif_one)
		and FileAccess.get_md5(original) == FileAccess.get_md5(gif_two) and FileAccess.get_md5(sheet) != first_sheet,
		"adding wave.gif again keeps the first sheet and the first original GIF in _removed (the same GIF again moves nothing)")

	var update := SCRATCH.path_join("same_names_update/same-names")
	DirAccess.make_dir_recursive_absolute(update.path_join("idle"))
	var first_frame := FileAccess.get_md5(folder.path_join("idle/001.png"))
	var second_frame := FileAccess.get_md5(folder.path_join("idle/002.png"))
	_gradient(8 * 40, 50, 93).save_png(update.path_join("walk_8x1.png"))
	_gradient(300, 330, 94).save_png(update.path_join("idle/001.png"))
	var updated := BuddyImporter.import_folder(update, dest, BuddyImporter.Mode.UPDATE)
	_check(updated.size() == 1 and updated[0].ok and FileAccess.get_md5(folder.path_join("_removed/walk_8x1 (2).png")) == FileAccess.get_md5(run)
		and FileAccess.get_md5(folder.path_join("_removed/idle/001.png")) == first_frame
		and FileAccess.get_md5(folder.path_join("idle/002.png")) == second_frame
		and FileAccess.get_md5(folder.path_join("idle/001.png")) == FileAccess.get_md5(update.path_join("idle/001.png")),
		"updating a buddy from a folder of the same name (as the inbox does) moves the walk_8x1.png and idle/001.png it brings new ones of into _removed, under names of their own there")


## Hidden files and folders in a buddy's folder (a .git folder, a .gitignore, a .DS_Store among
## its frames) stay across adding pictures, although every add builds the buddy anew in a staging
## folder: those at the top are moved across as they are (a git hook stays one that can be run),
## those deeper down go with their folder. No old folder is left behind.
func _check_adding_keeps_hidden_files(dest: String) -> void:
	var made := BuddyImporter.create("Hidden Kept", dest)
	var folder := dest.path_join("hidden-kept")
	if not made.ok:
		_check(false, "the throwaway buddy with hidden files is made: %s" % made.summary())
		return
	var texts := {".git/config": "[core]\n", ".git/hooks/pre-commit": "#!/bin/sh\n", ".gitignore": "*.tmp\n", "idle/.DS_Store": "finder\n"}
	for place: String in texts.keys():
		DirAccess.make_dir_recursive_absolute(folder.path_join(place).get_base_dir())
		BuddyImporter._write_text(folder.path_join(place), texts[place])
	var hook := folder.path_join(".git/hooks/pre-commit")
	var runnable := FileAccess.UNIX_READ_OWNER | FileAccess.UNIX_WRITE_OWNER | FileAccess.UNIX_EXECUTE_OWNER
	var can_run := not OS.has_feature("windows") and FileAccess.set_unix_permissions(hook, runnable) == OK
	var pictures := SCRATCH.path_join("pictures")
	DirAccess.make_dir_recursive_absolute(pictures)
	_gradient(4 * 40, 50, 95).save_png(pictures.path_join("hop_4x1.png"))
	var added := BuddyImporter.add_files(folder, PackedStringArray([pictures.path_join("hop_4x1.png")]))
	_gradient(40, 50, 96).save_png(pictures.path_join("drag.png"))
	var replaced := BuddyImporter.add_files(folder, PackedStringArray([pictures.path_join("drag.png")]), "sit")
	var all_there := true
	for place: String in texts.keys():
		all_there = all_there and FileAccess.file_exists(folder.path_join(place)) and FileAccess.get_file_as_string(folder.path_join(place)) == texts[place]
	var left := DirAccess.get_directories_at(dest)
	var old_left := Array(left).any(func(sub: String) -> bool: return sub.begins_with(".old-") or sub.begins_with(".staging-"))
	_check(added.ok and replaced.ok and all_there and not old_left and FileAccess.file_exists(folder.path_join("hop_4x1.png")),
		"a buddy's .git folder, its .gitignore and a .DS_Store among its frames stay across adding pictures and Replace, and no old folder is left behind")
	if can_run:
		_check(FileAccess.get_unix_permissions(hook) & FileAccess.UNIX_EXECUTE_OWNER != 0,
			"and the hidden folders at the top are moved across as they are, not copied: a git hook can still be run")


## A buddy's folder may hold a link (a symbolic link) to a folder of frames kept elsewhere, which
## other buddies may share. Adding pictures builds the buddy anew, with the link in it again,
## then takes its old folder away: what the link points at stays as it is. (Not checked where
## links cannot be made, as on Windows without the right to.)
func _check_adding_keeps_linked_folders(dest: String) -> void:
	var made := BuddyImporter.create("Linked Frames", dest)
	var folder := dest.path_join("linked-frames")
	var shared := SCRATCH.path_join("shared_frames")
	DirAccess.make_dir_recursive_absolute(shared)
	_gradient(40, 50, 97).save_png(shared.path_join("001.png"))
	_gradient(40, 50, 98).save_png(shared.path_join("002.png"))
	var linked := FAILED
	if made.ok:
		linked = DirAccess.open(folder).create_link(ProjectSettings.globalize_path(shared),
			ProjectSettings.globalize_path(folder.path_join("wave")))
	if linked != OK:
		return
	var pictures := SCRATCH.path_join("pictures")
	DirAccess.make_dir_recursive_absolute(pictures)
	_gradient(4 * 40, 50, 99).save_png(pictures.path_join("sit_4x1.png"))
	var added := BuddyImporter.add_files(folder, PackedStringArray([pictures.path_join("sit_4x1.png")]))
	_check(added.ok and Array(DirAccess.get_files_at(shared)) == ["001.png", "002.png"]
		and FileAccess.get_md5(folder.path_join("wave/002.png")) == FileAccess.get_md5(shared.path_join("002.png")),
		"a folder of frames a buddy links to elsewhere keeps its frames when pictures are added (the buddy still shows them)")


## A buddy's whole folder may be a link to a folder kept elsewhere (the user's own copy of it,
## under git, say). Adding pictures changes that folder where it is: it keeps its files, hidden
## ones included, and gets the new one, and the link stays a link to it, whether it says where it
## leads in full or from where it is. Updating it afresh (as --replace does) puts a folder of its
## own in the link's place and leaves the folder it led to as it is; and a link to a folder that
## holds the characters folder itself is refused. (Not checked where links cannot be made.)
func _check_adding_to_a_linked_buddy(dest: String) -> void:
	var elsewhere := SCRATCH.path_join("own_copies")
	var whole := BuddyImporter.create("Whole", elsewhere)
	var near := BuddyImporter.create("Near", elsewhere)
	if not whole.ok or not near.ok:
		_check(false, "the buddies kept elsewhere, to link to, are made: %s %s" % [whole.summary(), near.summary()])
		return
	for folder: String in [whole.folder, near.folder]:
		DirAccess.make_dir_recursive_absolute(folder.path_join(".git"))
		BuddyImporter._write_text(folder.path_join(".git/config"), "[core]\n")
		BuddyImporter._write_text(folder.path_join("notes.txt"), "my notes\n")
	var chars := DirAccess.open(dest)
	if chars.create_link(ProjectSettings.globalize_path(whole.folder), ProjectSettings.globalize_path(dest.path_join("whole-link"))) != OK:
		return
	chars.create_link("../own_copies/near", ProjectSettings.globalize_path(dest.path_join("near-link")))  # (from where it is)
	var hop := SCRATCH.path_join("pictures/hop_4x1.png")
	DirAccess.make_dir_recursive_absolute(hop.get_base_dir())
	_gradient(4 * 40, 50, 106).save_png(hop)
	for pair: Array in [["whole-link", whole.folder, "in full"], ["near-link", near.folder, "from where it is"]]:
		var before := _files_with_sums(pair[1])
		var added := BuddyImporter.add_files(dest.path_join(pair[0]), PackedStringArray([hop]))
		var after := _files_with_sums(pair[1])
		var kept := before.has(".git/config") and before.has("notes.txt")
		for place: String in before.keys():
			kept = kept and (after.get(place) == before[place] or place == SpritePackLoader.MANIFEST_NAME)
		var left := Array(DirAccess.get_directories_at(elsewhere)) + Array(DirAccess.get_directories_at(dest))
		_check(added.ok and kept and after.get("hop_4x1.png") == FileAccess.get_md5(hop) and chars.is_link(pair[0])
			and not left.any(func(sub: String) -> bool: return sub.begins_with(".old-") or sub.begins_with(".staging-")),
			"a buddy whose whole folder is a link to a folder elsewhere (one saying where it leads %s): adding a picture changes that folder, which keeps its files (.git included) and gets the new one, and the link stays a link to it" % pair[2])

	var afresh := SCRATCH.path_join("afresh/whole-link")
	DirAccess.make_dir_recursive_absolute(afresh)
	_gradient(40, 50, 107).save_png(afresh.path_join("idle.png"))
	var before_afresh := _files_with_sums(whole.folder)
	var replaced := BuddyImporter.import_folder(afresh, dest, BuddyImporter.Mode.REPLACE)
	_check(replaced.size() == 1 and replaced[0].ok and not chars.is_link("whole-link") and FileAccess.file_exists(dest.path_join("whole-link/idle.png"))
		and _files_with_sums(whole.folder) == before_afresh and "\n".join(replaced[0].notes).contains("left as it is"),
		"updating that buddy afresh (as --replace does) puts a folder of its own in the link's place, and leaves the folder it led to as it is")

	if chars.create_link(ProjectSettings.globalize_path(dest), ProjectSettings.globalize_path(dest.path_join("round-link"))) == OK:
		var looped := BuddyImporter.add_files(dest.path_join("round-link"), PackedStringArray([hop]))
		_check(not looped.ok and looped.error.contains("holds the characters folder") and not FileAccess.file_exists(dest.path_join("hop_4x1.png")),
			"a buddy's folder that is a link to the characters folder itself is refused, and nothing is changed")
		DirAccess.remove_absolute(dest.path_join("round-link"))


## A buddy's folder that is a link the importer cannot follow for certain is refused with a
## message saying so, and nothing is changed: here a link to a folder that is not there (on a
## drive that was unplugged, say), by Add pictures and by an update from a folder of the same
## name (as the inbox does) alike. Updating it afresh (as --replace does) puts a folder of its
## own in the link's place. And how Godot says on Windows that it could not read a link (it gives
## back the path itself, in the system's own form) is taken as no answer, not as a link that
## leads to itself, so such a link is never taken for a folder of the buddy's own. (The links are
## not checked where they cannot be made.)
func _check_links_that_lead_nowhere(dest: String) -> void:
	_check(BuddyImporter._link_answer("\\\\?\\C:\\Users\\me\\chars\\pipkin", true) == ""
		and BuddyImporter._link_answer("\\\\server\\share\\chars\\pipkin", true) == ""
		and BuddyImporter._link_answer("C:/Users/me/own/pipkin", true) == "C:/Users/me/own/pipkin"
		and BuddyImporter._link_answer("UNC/server/share/own/pipkin", true) == "//server/share/own/pipkin"
		and BuddyImporter._link_answer("../own/pipkin", false) == "../own/pipkin",
		"Godot's answer on Windows when it cannot read a link (the path itself, with \\) counts as no answer; what it read, and a network share, are taken as they are")
	var gone := ProjectSettings.globalize_path(SCRATCH.path_join("gone_away/pipkin"))  # (never made)
	var chars := DirAccess.open(dest)
	var link := dest.path_join("nowhere-link")
	if chars.create_link(gone, ProjectSettings.globalize_path(link)) != OK:
		return
	var hop := SCRATCH.path_join("nowhere/hop_4x1.png")
	DirAccess.make_dir_recursive_absolute(hop.get_base_dir())
	_gradient(4 * 40, 50, 111).save_png(hop)
	var update := SCRATCH.path_join("nowhere_update/nowhere-link")
	DirAccess.make_dir_recursive_absolute(update)
	_gradient(4 * 40, 50, 112).save_png(update.path_join("hop_4x1.png"))
	var added := BuddyImporter.add_files(link, PackedStringArray([hop]))
	var updated := BuddyImporter.import_folder(update, dest, BuddyImporter.Mode.UPDATE)
	var left := Array(DirAccess.get_directories_at(dest)).filter(func(sub: String) -> bool: return sub.begins_with(".old-") or sub.begins_with(".staging-"))
	_check(not added.ok and added.error.contains("is a link to a folder that could not be found or opened")
		and updated.size() == 1 and not updated[0].ok and updated[0].error == added.error
		and chars.is_link("nowhere-link") and chars.read_link("nowhere-link") == gone and not DirAccess.dir_exists_absolute(gone) and left.is_empty(),
		"a buddy's folder that is a link to a folder that is not there: Add pictures and an update from a folder of its name (as the inbox does) are refused, saying so, and the link is left as it is")
	var afresh := SCRATCH.path_join("nowhere_afresh/nowhere-link")
	DirAccess.make_dir_recursive_absolute(afresh)
	_gradient(40, 50, 113).save_png(afresh.path_join("idle.png"))
	var replaced := BuddyImporter.import_folder(afresh, dest, BuddyImporter.Mode.REPLACE)
	_check(replaced.size() == 1 and replaced[0].ok and not chars.is_link("nowhere-link") and FileAccess.file_exists(link.path_join("idle.png"))
		and "\n".join(replaced[0].notes).contains("a folder that could not be found"),
		"updating that buddy afresh (as --replace does) puts a folder of its own in place of the link that leads nowhere, and says so")


## A link to a buddy's folder that says where it leads from where it is ("../../buddies/pipkin",
## as `ln -sr` makes one) is followed from where it really is, also when the characters folder is
## reached through another link (a data folder moved to another disk and linked back, say): adding
## a picture changes the folder the link shows, not another of that name that the path's text
## would lead to. A link to the folder that really holds the characters folder is refused, also
## when the characters folder is reached through a link. (Not checked where links cannot be made.)
func _check_links_followed_from_where_they_are() -> void:
	var base := SCRATCH.path_join("followed")
	var data := base.path_join("phys/data")
	DirAccess.make_dir_recursive_absolute(data.path_join("chars"))
	DirAccess.make_dir_recursive_absolute(base.path_join("q/deep"))
	var real := BuddyImporter.create("Pipkin", base.path_join("phys/buddies"))
	var decoy := BuddyImporter.create("Pipkin", base.path_join("q/deep/buddies"))  # (where the text "../../buddies" leads from the alias)
	if not real.ok or not decoy.ok:
		_check(false, "the buddies to link to are made: %s %s" % [real.summary(), decoy.summary()])
		return
	if DirAccess.open(base).create_link(ProjectSettings.globalize_path(data), ProjectSettings.globalize_path(base.path_join("q/deep/alias"))) != OK:
		return
	var physical := DirAccess.open(data.path_join("chars"))
	physical.create_link("../../buddies/pipkin", ProjectSettings.globalize_path(data.path_join("chars/pipkin")))
	var chars := base.path_join("q/deep/alias/chars")  # (the characters folder, as the app reaches it)
	var hop := base.path_join("hop_4x1.png")
	_gradient(4 * 40, 50, 114).save_png(hop)
	var added := BuddyImporter.add_files(chars.path_join("pipkin"), PackedStringArray([hop]))
	_check(added.ok and FileAccess.file_exists(real.folder.path_join("hop_4x1.png")) and not FileAccess.file_exists(decoy.folder.path_join("hop_4x1.png"))
		and FileAccess.file_exists(chars.path_join("pipkin/hop_4x1.png")) and physical.is_link("pipkin"),
		"a link saying where the buddy is from where it is, in a characters folder reached through another link: adding a picture changes the folder the link shows, not another of that name the path's text leads to, and the link stays a link")
	var before := _files_with_sums(data)  # (taken without the link, which leads back into it)
	physical.create_link(ProjectSettings.globalize_path(data), ProjectSettings.globalize_path(data.path_join("chars/loop")))
	var looped := BuddyImporter.add_files(chars.path_join("loop"), PackedStringArray([hop]))
	var still_a_link := physical.is_link("loop")
	DirAccess.remove_absolute(data.path_join("chars/loop"))
	_check(not looped.ok and looped.error.contains("holds the characters folder") and still_a_link and _files_with_sums(data) == before,
		"a link to the folder that really holds the characters folder is refused, also when the characters folder is reached through a link, and nothing is changed")


## Adding pictures keeps the rest of a buddy's folder as it is (the user's own copy of a buddy,
## inside a Godot project, say). Godot's .import files stay; the one of a picture moved into
## _removed goes with it, and one whose picture is not there (which would stop the buddy loading)
## is moved there too. A script stays one that can be run. Links inside the folder stay links,
## saying what they said: to a file, to a folder, and to nowhere. Nothing is written through a
## link: character.json kept elsewhere and linked in is moved into _removed as a link before the
## new one is written, and a linked folder of frames that an update from a folder (as the inbox
## does) adds a frame to becomes a folder of the buddy's own first; what they lead to is left as
## it is. (Permissions are not checked on Windows; links not where they cannot be made.)
func _check_adding_keeps_what_is_in_the_folder(dest: String) -> void:
	var made := BuddyImporter.create("Own Copy", dest)
	var folder := dest.path_join("own-copy")
	if not made.ok:
		_check(false, "the throwaway buddy kept as one's own copy is made: %s" % made.summary())
		return
	var notes := {"walk_8x1.png.import": "[remap]\nimporter=\"texture\"\n", "idle/001.png.import": "[remap]\nimporter=\"texture\"\n",
		"sleep.png.import": "[remap]\nimporter=\"keep\"\n", "ghost.png.import": "[remap]\nimporter=\"texture\"\n"}
	for place: String in notes.keys():
		BuddyImporter._write_text(folder.path_join(place), notes[place])
	var script := folder.path_join("export.sh")
	BuddyImporter._write_text(script, "#!/bin/sh\necho hi\n")
	var runnable := FileAccess.UNIX_READ_OWNER | FileAccess.UNIX_WRITE_OWNER | FileAccess.UNIX_EXECUTE_OWNER
	var can_run := not OS.has_feature("windows") and FileAccess.set_unix_permissions(script, runnable) == OK
	var outside := SCRATCH.path_join("own_copy_outside")
	DirAccess.make_dir_recursive_absolute(outside.path_join("frames"))
	_gradient(40, 50, 115).save_png(outside.path_join("frames/001.png"))
	_gradient(40, 50, 116).save_png(outside.path_join("frames/002.png"))
	_gradient(40, 50, 117).save_png(outside.path_join("pose.png"))
	var inside := DirAccess.open(folder)
	var texts := {"pose_link.png": "../../own_copy_outside/pose.png", "wave": ProjectSettings.globalize_path(outside.path_join("frames")),
		"notes_link.txt": "nowhere/at_all.txt"}
	var can_link := true
	for place: String in texts.keys():
		can_link = can_link and inside.create_link(texts[place], ProjectSettings.globalize_path(folder.path_join(place))) == OK
	var outside_before := _files_with_sums(outside)
	var pictures := SCRATCH.path_join("own_copy_pictures")
	DirAccess.make_dir_recursive_absolute(pictures)
	_gradient(4 * 40, 50, 118).save_png(pictures.path_join("hop_4x1.png"))
	_gradient(4 * 300, 330, 119).save_png(pictures.path_join("sleep_4x1.png"))
	var old_sleep := FileAccess.get_md5(folder.path_join("sleep.png"))
	var added := BuddyImporter.add_files(folder, PackedStringArray([pictures.path_join("hop_4x1.png"), pictures.path_join("sleep_4x1.png")]))
	var kept := added.ok
	for place: String in ["walk_8x1.png.import", "idle/001.png.import"]:
		kept = kept and FileAccess.get_file_as_string(folder.path_join(place)) == notes[place]
	_check(kept and FileAccess.get_md5(folder.path_join("_removed/sleep.png")) == old_sleep
		and FileAccess.get_file_as_string(folder.path_join("_removed/sleep.png.import")) == notes["sleep.png.import"]
		and not FileAccess.file_exists(folder.path_join("sleep.png.import"))
		and FileAccess.get_file_as_string(folder.path_join("_removed/ghost.png.import")) == notes["ghost.png.import"]
		and not FileAccess.file_exists(folder.path_join("ghost.png.import")) and "\n".join(added.notes).contains("as ghost.png is not there"),
		"adding pictures keeps a buddy's .import files; the one of a picture moved into _removed goes with it, and one whose picture is not there is moved there too, and that is said")
	if can_run:
		_check(added.ok and FileAccess.get_unix_permissions(script) & FileAccess.UNIX_EXECUTE_OWNER != 0,
			"and a script in the buddy's folder stays one that can be run")
	if not can_link:
		return
	var links_kept := added.ok
	for place: String in texts.keys():
		links_kept = links_kept and inside.is_link(place) and inside.read_link(place) == texts[place]
	_check(links_kept and FileAccess.get_md5(folder.path_join("wave/002.png")) == outside_before["frames/002.png"] and _files_with_sums(outside) == outside_before,
		"and links inside the buddy's folder stay links, saying what they said (to a file, from where it is; to a folder of frames; to nowhere), and what they lead to is left as it is")

	var own_manifest := outside.path_join("character.json")
	DirAccess.copy_absolute(folder.path_join("character.json"), own_manifest)
	DirAccess.remove_absolute(folder.path_join("character.json"))
	inside.create_link(ProjectSettings.globalize_path(own_manifest), ProjectSettings.globalize_path(folder.path_join("character.json")))
	outside_before = _files_with_sums(outside)
	var update := SCRATCH.path_join("own_copy_update/own-copy")
	DirAccess.make_dir_recursive_absolute(update.path_join("wave"))
	_gradient(4 * 40, 50, 120).save_png(update.path_join("jump_4x1.png"))
	_gradient(40, 50, 121).save_png(update.path_join("wave/003.png"))
	var updated := BuddyImporter.import_folder(update, dest, BuddyImporter.Mode.UPDATE)
	var said := "\n".join(updated[0].notes) if updated.size() == 1 else ""
	_check(updated.size() == 1 and updated[0].ok and _files_with_sums(outside) == outside_before
		and not inside.is_link("wave") and Array(DirAccess.get_files_at(folder.path_join("wave"))) == ["001.png", "002.png", "003.png"]
		and not inside.is_link("character.json") and DirAccess.open(folder.path_join("_removed")).is_link("character.json")
		and said.contains("wave was a link to") and said.contains("character.json was a link to"),
		"nothing is written through a link: an update from a folder (as the inbox does) makes a linked folder of frames it adds a frame to a folder of the buddy's own first, and moves a linked character.json into _removed before writing a new one; what they led to is left as it is, and that is said")


## Every file under [param dir], hidden ones included, by its path inside it, with what is in it.
## [param inside] is the path so far (for the folders in it).
func _files_with_sums(dir: String, inside: String = "") -> Dictionary:
	var out := {}
	var access := DirAccess.open(dir.path_join(inside) if inside != "" else dir)
	if access == null:
		return out
	access.include_hidden = true
	for file in access.get_files():
		var place := inside.path_join(file) if inside != "" else file
		out[place] = FileAccess.get_md5(dir.path_join(place))
	for sub in access.get_directories():
		out.merge(_files_with_sums(dir, inside.path_join(sub) if inside != "" else sub))
	return out


## Every picture under [param dir], by its path inside it, with what is in it, to tell whether
## any was lost. [param inside] is the path so far (for the folders in it).
func _pictures_in(dir: String, inside: String = "") -> Dictionary:
	var out := {}
	var here := dir.path_join(inside) if inside != "" else dir
	for file in DirAccess.get_files_at(here):
		if SpritePackLoader.is_image(file):
			out[inside.path_join(file) if inside != "" else file] = FileAccess.get_md5(here.path_join(file))
	for sub in DirAccess.get_directories_at(here):
		out.merge(_pictures_in(dir, inside.path_join(sub) if inside != "" else sub))
	return out


## Paints a corner of the picture at [param path] [param colour] and saves it again under the
## same name, as a paint program would.
func _touch_up(path: String, colour: Color) -> void:
	var image := Image.load_from_file(ProjectSettings.globalize_path(path))
	image.convert(Image.FORMAT_RGBA8)
	image.fill_rect(Rect2i(0, 0, 6, 6), colour)
	image.save_png(path)


## The colour of a pixel near the top left of the first frame the animation editor shows.
func _first_frame_pixel(editor: Node) -> Color:
	var frames: Array = editor.get("_frames")
	return (frames[0] as Texture2D).get_image().get_pixel(2, 2) if not frames.is_empty() else Color.TRANSPARENT


## The scratch folder the editing checks make their throwaway buddies in.
func _editing_scratch() -> String:
	return SCRATCH.path_join("editing")


## True if the animation editor is on one of the throwaway buddies. Otherwise a check fails, and
## the caller writes nothing: no buddy that ships with the app is ever saved by these checks.
func _in_scratch(editor: Node) -> bool:
	var dir := str(editor.get("_dir"))
	if dir.begins_with(_editing_scratch() + "/"):
		return true
	_check(false, "the editor is on a throwaway buddy before anything is written (it is on '%s')" % dir)
	return false


## Presses Save in the animation editor, if it is on a throwaway buddy.
func _press_save(editor: Node) -> void:
	if _in_scratch(editor):
		(editor.get("_save_button") as Button).pressed.emit()


## Answers Save to the editor's "save first?" question, if it is on a throwaway buddy.
func _answer_save(editor: Node) -> void:
	var question: ConfirmationDialog = editor.get("_question")
	if question == null:
		_check(false, "the editor asks whether to save first")
	elif _in_scratch(editor):
		question.get_ok_button().pressed.emit()


## Every file and folder under [param dir], with when each file last changed and its size, to
## tell whether anything there was changed.
func _files_with_times(dir: String) -> Dictionary:
	var out := {}
	var access := DirAccess.open(dir)
	if access == null:
		return out
	access.include_hidden = true
	for file in access.get_files():
		var path := dir.path_join(file)
		out[path] = "%d %d" % [FileAccess.get_modified_time(path), FileAccess.get_size(path)]
	for sub in access.get_directories():
		out[dir.path_join(sub) + "/"] = ""
		out.merge(_files_with_times(dir.path_join(sub)))
	return out


## Types [param text] into the animation editor's name box and presses Add.
func _type_animation_name(editor: Node, text: String) -> void:
	(editor.get("_new_name") as LineEdit).text = text
	(editor.get("_add_button") as Button).pressed.emit()


## Clicks the animation [param key] in the editor's list. If it is not there, a check fails
## and nothing is clicked (so what comes next, a Remove say, does not act on another one);
## returns false then.
func _pick_animation(editor: Node, key: String) -> bool:
	var index := (editor.get("_keys") as Array).find(key)
	if index < 0:
		_check(false, "the animation %s is in the editor's list, to be picked (the list: %s)" % [key, editor.get("_keys")])
		return false
	var list: ItemList = editor.get("_clip_list")
	list.select(index)
	list.item_selected.emit(index)
	return true


## Chooses [param choice] in the editor's "Picture" list.
func _choose_picture(editor: Node, choice: String) -> void:
	var index := (editor.get("_choices") as Array).find(choice)
	var picture: OptionButton = editor.get("_picture")
	picture.select(index)
	picture.item_selected.emit(index)


## The animation picked in the editor's list ("" if none).
func _picked_clip(editor: Node) -> String:
	var list: ItemList = editor.get("_clip_list")
	var picked := list.get_selected_items()
	return list.get_item_text(picked[0]) if not picked.is_empty() else ""


## What character.json would say about the animation [param key] as it is in the editor.
func _clip_entry(editor: Node, key: String) -> Dictionary:
	var src: SpritePackLoader.ClipSource = (editor.get("_sources") as Dictionary).get(key)
	return src.to_manifest() if src != null else {}


## Settings bugs that were found and fixed: two copies of the app saving the same file, and a
## change made in one of them reaching the other.
func _test_settings_fixes() -> void:
	print("Settings: two copies of the app, and passing changes on")
	var real_file := AppSettings.file_path
	AppSettings.file_path = SCRATCH.path_join("two_copies.json")
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	DirAccess.remove_absolute(AppSettings.file_path)

	# On the first run there is no file yet: what the other copy saves first is still kept.
	var mates := AppSettings.load_from_disk()
	var studio := AppSettings.load_from_disk()
	studio.wander = false
	studio.save()
	mates.bpm = 160.0
	mates.save()
	var both := AppSettings.load_from_disk()
	_check(not both.wander and both.bpm == 160.0 and not mates.wander,
		"before there is a settings file, two copies still keep each other's changes")

	# A copy looks at the file now and then, and takes over what the other one saved.
	var heard := [0]
	mates.changed.connect(func() -> void: heard[0] += 1)
	studio.gravity = false
	studio.save()
	mates.take_over_saved()
	_check(not mates.gravity and heard[0] == 1, "a change saved by the other copy is taken over without waiting for a save here, and said")
	mates.take_over_saved()
	_check(heard[0] == 1, "and only once")
	mates.effects = false
	mates.save()
	_check(heard[0] == 2, "every save says something changed, so the app and an open Settings page can follow")
	var throwaway := AppSettings.new()
	throwaway.persist = false
	var told := [false]
	throwaway.changed.connect(func() -> void: told[0] = true)
	throwaway.wander = false
	throwaway.save()
	throwaway.take_over_saved()
	_check(told[0] and throwaway.gravity, "even in a run that saves nothing, which takes nothing over either")

	# The copy that shows the mates keeps its own list of them: each mate holds on to its entry.
	mates.shows_mates = true
	var entry: MateSettings = mates.mates[0]
	studio.take_over_saved()
	studio.auto_dance = false
	studio.mates[0].scale = 3.0
	studio.save()
	entry.scale = 2.0
	mates.save()
	_check(mates.mates[0] == entry and not mates.auto_dance, "taking over the other copy's changes leaves the mates' own entries in place")
	entry.scale = 1.5
	mates.save()
	_check(is_equal_approx(AppSettings.load_from_disk().mates[0].scale, 1.5), "so a mate's next change of size is still saved")

	# Buddy Studio on its own shows no mates, so it takes over the mates' changes to them.
	entry.character = "ember"
	mates.save()
	studio.take_over_saved()
	studio.bpm = 80.0
	studio.save()
	_check(studio.mates[0].character == "ember" and AppSettings.load_from_disk().mates[0].character == "ember",
		"Buddy Studio on its own takes over a mate's new character, and does not write the old one back")

	# With automatic saving off, a change waiting for "Save now" is not lost to the other copy's.
	studio.auto_save = false
	studio.save(true)
	studio.wander = true
	studio.save()
	mates.take_over_saved()
	mates.click_through = false
	mates.save(true)  # ("Save now": the mates took over automatic saving being off, too)
	studio.take_over_saved()
	_check(studio.wander and not studio.click_through and studio.unsaved and not mates.auto_save,
		"a copy takes over the other's changes and keeps its own unsaved one")
	studio.save(true)
	var last := AppSettings.load_from_disk()
	_check(last.wander and not last.click_through and last.bpm == 80.0, "until it is saved, with both")

	# A value out of range in the file is read as the nearest one allowed, and is no change.
	BuddyConfig.write_json(AppSettings.file_path, {"bpm": 999, "wander": "no"})
	var odd := AppSettings.load_from_disk()
	var odd_heard := [0]
	odd.changed.connect(func() -> void: odd_heard[0] += 1)
	odd.take_over_saved()
	_check(odd.bpm == 240.0 and odd.wander and odd_heard[0] == 0, "a file with odd values in it is not taken for a change again and again")

	# A value of the wrong kind typed into the file while the app runs, next to a good change.
	_check(AppSettings.same_value(60, 60.0) and not AppSettings.same_value("no", true) and not AppSettings.same_value([], {})
		and not AppSettings.same_value(null, false) and AppSettings.same_value([{"a": 1.0}], [{"a": 1.0}]),
		"settings values are compared safely, whatever kinds they are")
	var running := AppSettings.load_from_disk()
	running.save()
	var running_heard := [0]
	running.changed.connect(func() -> void: running_heard[0] += 1)
	var edited: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(AppSettings.file_path))
	edited["gravity"] = false
	edited["wander"] = "no"
	edited["mates"] = "kori"
	edited["disabled_moves"] = {"backflip": true}
	BuddyConfig.write_json(AppSettings.file_path, edited)
	running.take_over_saved()
	_check(not running.gravity and running.wander and running.mates.size() == 1 and running.move_enabled("backflip")
		and running_heard[0] == 1, "a good change is taken over and the values of the wrong kind left out, said once")
	edited["bpm"] = 100
	BuddyConfig.write_json(AppSettings.file_path, edited)
	running.effects = false
	running.save()  # (a save looks at the file first, the same way)
	var written := AppSettings.load_from_disk()
	_check(written.bpm == 100.0 and not written.effects and not written.gravity and written.wander
		and (JSON.parse_string(FileAccess.get_file_as_string(AppSettings.file_path)) as Dictionary)["wander"] == true,
		"and a save takes over the good ones too, and writes sound values over the others")

	# The file is broken while the app runs: kept before the next save writes over it.
	DirAccess.remove_absolute(AppSettings.file_path + ".unreadable")
	print("  (Godot prints an error about the settings file next: it is damaged on purpose.)")
	UserFiles.write_text(AppSettings.file_path, "{\"wander\": fals")
	running.take_over_saved()
	running.save()
	_check(FileAccess.get_file_as_string(AppSettings.file_path + ".unreadable") == "{\"wander\": fals"
		and AppSettings.load_from_disk().bpm == 100.0, "a settings file broken while the app runs is kept before it is saved over")
	DirAccess.remove_absolute(AppSettings.file_path + ".unreadable")
	DirAccess.remove_absolute(AppSettings.file_path)
	AppSettings.file_path = real_file


## Settings bugs that were found and fixed on the Settings page and in the windows around it.
func _test_settings_page_fixes() -> void:
	print("Settings page: in step with the menu, odd values, the interface size")
	var settings := AppSettings.new()
	settings.persist = false
	var studio: Node = load("res://tools/buddy_studio.tscn").instantiate()
	studio.set("hosted", true)
	studio.set("settings", settings)
	root.add_child(studio)
	var page: Control = studio.call("tab", "settings")
	var wander: CheckButton = (page.get("_switches") as Dictionary)["wander"]
	var tempo: OptionButton = page.get("_tempo")

	# A mate's menu changes the settings and saves them, while the page is in front.
	settings.wander = false
	settings.bpm = 160.0
	settings.save()
	_check(not wander.button_pressed and tempo.text == Labels.text("menu.tempo_bpm", {"bpm": 160}),
		"the page shows a change made in a mate's menu while it is open")
	settings.bpm = 90.0
	settings.save()
	_check(tempo.selected == -1 and tempo.text == Labels.text("menu.tempo_bpm", {"bpm": 90}),
		"a tempo that is not one offered is shown as it is, not as the nearest one")
	tempo.select(2)
	tempo.item_selected.emit(2)
	_check(settings.bpm == AppSettings.TEMPOS[2] and tempo.selected == 2, "and picking one from the list still works")

	# The mate the page was opened for goes away (removed from its menu).
	var gone := MateStage.new()
	studio.set("stage", gone)
	gone.free()
	_check(page.call("_mate") == null, "a mate that was removed is no longer the page's mate")
	settings.wander = true
	settings.save()
	_check(wander.button_pressed, "and the page carries on")
	studio.free()

	# Changing the interface size resizes Buddy Studio's window straight away.
	var window := Window.new()
	window.min_size = Vector2i(400, 300)
	window.size = Vector2i(400, 300)
	root.add_child(window)
	StudioUI.ScaleFollower.attach(window, 0)
	Platform.interface_scale = 1.5
	StudioUI.ScaleFollower.rescale(window)
	_check(is_equal_approx(window.content_scale_factor, 1.5) and window.size == Vector2i(600, 450),
		"a bigger interface size makes the Studio's window bigger at once: %s" % window.size)
	Platform.interface_scale = 1.0
	StudioUI.ScaleFollower.rescale(window)
	_check(is_equal_approx(window.content_scale_factor, 1.0) and window.size == Vector2i(400, 300),
		"and a smaller one smaller again: %s" % window.size)
	window.queue_free()  # (not free(): its follower is only added to it at the end of the frame)
	# A window freed at once (as the race's is in _test_race_in_the_app, freed with the app that holds
	# it) never gets its follower, which is freed at the end of the frame instead (checked in
	# _leave_nothing_behind).
	var brief := Window.new()
	StudioUI.ScaleFollower.attach(brief, 0)
	_brief_follower = (brief.get_meta("scale_follower") as Node).get_instance_id()
	brief.free()
	Platform.interface_scale = 0.0
	_check(StudioUI.ScaleFollower.smallest_size(Vector2i(800, 560), 2.0, Vector2i(1920, 1040)) == Vector2i(1600, 1000)
		and StudioUI.ScaleFollower.smallest_size(Vector2i(800, 560), 1.5, Vector2i(1920, 1040)) == Vector2i(1200, 840),
		"at 200% on a 1080p screen the Studio's smallest size still fits on the screen")
	var follower := StudioUI.ScaleFollower.new()
	var screen := Vector2i(1920, 1040)
	var at_150 := follower.resized(Vector2i(1280, 820), 1.0, 1.5, screen, Vector2i(1200, 840))
	var back_at_100 := follower.resized(at_150, 1.5, 1.0, screen, Vector2i(800, 560))
	_check(at_150 == Vector2i(1880, 1000) and back_at_100 == Vector2i(1280, 820),
		"150%% and back gives the Studio its own size again, though 150%% had to be cut down to fit: %s, %s" % [at_150, back_at_100])
	_check(follower.resized(Vector2i(1000, 700), 1.0, 1.25, screen, Vector2i(1000, 700)) == Vector2i(1250, 875),
		"a window the user resized in between grows from the size they gave it")
	follower.free()
	# Opened at 150% (cut down to fit the screen by show_on_current_screen), then 100%.
	var opened := Window.new()
	follower = StudioUI.ScaleFollower.new()
	opened.set_meta("scale_follower", follower)
	StudioUI.ScaleFollower.remember(opened, Vector2(1280, 820), Vector2i(1880, 1000))
	_check(follower.resized(Vector2i(1880, 1000), 1.5, 1.0, screen, Vector2i(800, 560)) == Vector2i(1280, 820),
		"a Studio opened at 150% and cut down to fit is 1280 x 820 again at 100%, not smaller")
	follower.free()
	opened.free()


## Starting options and Smoothness against the rest of the app: --dance and --nap, and how often
## the app looks at the mates with "As smooth as the screen".
func _test_settings_options() -> void:
	print("Settings: --dance and --nap, and Smoothness")
	var app := BuddyDesktopApp.new()
	app.options = CommandLine.parse(PackedStringArray(["--dance", "--nap"]))
	app.library.scan()
	app.conductor = Conductor.new(app.clock)
	app.settings.persist = false
	app.room = MateRoom.new()
	app.achievements = Achievements.new()  # (an empty list, kept nowhere)
	app.achievements.persist = false
	var window := Window.new()
	var stage := MateStage.new()
	stage.setup(app, window, MateSettings.new("kori"))
	app.stages.append(stage)
	app.start_as_asked()
	_check(app.conductor.party_on and stage.brain.state == MateBrain.State.SLEEP and app.achievements.enabled
		and app.achievements.value("parties") == 0 and app.achievements.value("naps") == 0,
		"--dance and --nap start the party and the naps, and count for no achievement (nobody started or caught them)")
	app.set_party(false)
	app.set_party(true)
	stage.brain.sleep()
	_check(app.achievements.value("parties") == 1 and app.achievements.value("naps") == 1, "a party or a nap started afterwards counts")
	stage.free()
	window.free()
	app.room.free()
	app.library.close_all()  # (its buddies' background work is called off and waited for)
	app.free()

	# The dances and moves of the party --dance starts are not counted either, however long it
	# goes on; those of a party started afterwards are.
	app = BuddyDesktopApp.new()
	app.options = CommandLine.parse(PackedStringArray(["--dance"]))
	app.library.scan()
	app.conductor = Conductor.new(app.clock)
	app.settings.persist = false
	app.room = MateRoom.new()
	app.achievements = Achievements.new()
	app.achievements.persist = false
	window = Window.new()
	stage = MateStage.new()
	stage.setup(app, window, MateSettings.new("kori"))
	app.stages.append(stage)
	var now := [0.0]
	app.clock.time_source = func() -> float: return now[0]
	app.start_as_asked()
	var party_frames := func(seconds: float) -> void:
		for i in range(int(seconds * 30.0)):
			now[0] += 1.0 / 30.0
			stage.brain.update(1.0 / 30.0)
	party_frames.call(20.0)
	var danced := stage.brain.state == MateBrain.State.DANCE
	_check(danced and app.achievements.value("dances") == 0 and app.achievements.value("moves_seen") == 0,
		"a mate dancing for 20 s in the --dance party earns nothing (dances %d, moves seen %d)"
			% [app.achievements.value("dances"), app.achievements.value("moves_seen")])
	app.set_party(false)
	var waited := 0.0
	while stage.brain.state == MateBrain.State.DANCE and waited < 30.0:  # (it finishes its move and stops)
		party_frames.call(1.0)
		waited += 1.0
	var stopped := stage.brain.state != MateBrain.State.DANCE
	app.set_party(true)
	party_frames.call(20.0)
	_check(stopped and app.achievements.value("dances") >= 1 and app.achievements.value("moves_seen") >= 1,
		"in a party started afterwards the dances and moves count (dances %d, moves seen %d)"
			% [app.achievements.value("dances"), app.achievements.value("moves_seen")])
	# (Dancing asked for the dance clips, decoded in the background: wait for that to finish, or
	# the test run can hang when it quits, on work still queued in Godot's thread pool.)
	stage.character.close()
	stage.free()
	window.free()
	app.room.free()
	app.library.close_all()  # (its buddies' background work is called off and waited for)
	app.free()

	# Godot's usual wait between two looks (6.9 ms) would hold "As smooth as the screen" to 145
	# frames a second on any screen.
	var usual: int = ProjectSettings.get_setting("application/run/low_processor_mode_sleep_usec", 6900)
	_check(BuddyDesktopApp.rest_between_frames(0, 240.0) == 4166 and BuddyDesktopApp.rest_between_frames(0, 165.0) == 6060,
		"\"As smooth as the screen\" waits less between frames on a 240 or 165 Hz screen")
	_check(BuddyDesktopApp.rest_between_frames(0, 60.0) == usual and BuddyDesktopApp.rest_between_frames(0, 0.0) == usual
		and BuddyDesktopApp.rest_between_frames(60, 240.0) == usual and BuddyDesktopApp.rest_between_frames(30, 0.0) == usual
		and BuddyDesktopApp.rest_between_frames(0, NAN) == usual and BuddyDesktopApp.rest_between_frames(0, -1.0) == usual,
		"and the usual wait otherwise (a slower screen, one that does not say, or a set number of frames a second)")


# ---- Mates bumping into each other --------------------------------------------------------------

func _test_mate_collisions() -> void:
	print("Mates bumping into each other")
	var library := CharacterLibrary.new()
	library.scan()
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var settings := AppSettings.new()
	settings.persist = false
	# Nobody wanders off or starts dancing while being watched.
	settings.wander = false
	settings.auto_dance = false
	_check(settings.collide and AppSettings.SWITCHES.has("collide"), "mates bump into each other unless that is switched off, and the switch is saved")
	# Each mate's shape (its width over its height) is fixed here, as its pictures were when these
	# checks were written, so that a buddy drawn afresh (wider or narrower) does not change what they
	# see; heights are always given. (The library is this test's own, so nothing else sees the shapes
	# it is given.) _check_every_buddy_bumps tries every buddy as it is drawn now, from this library
	# (each given back the shape it was first loaded with, which drawn remembers).
	var shapes := {"kori": 275.0 / 287.0, "ember": 19.0 / 32.0, "pebble": 283.0 / 274.0, "lark": 333.0 / 400.0,
			"rowan": 297.0 / 358.0, "sherlock": 225.0 / 296.0}
	var drawn := {}  # (each character's own shape, as drawn, from before it was first fixed here)
	var make := func(id: String, x: float, h: float = 150.0, seed_value: int = 11) -> MateBrain:
		var character := library.load_character(id)
		if not drawn.has(id):
			drawn[id] = character.aspect_ratio
		if shapes.has(id):
			character.aspect_ratio = shapes[id]
		return _crowd_brain(character, clock, conductor, settings, x, h, seed_value)
	var h := 150.0
	var frame := h / 60.0  # one character height a second, in pixels a frame

	# Walking into each other.
	var a: MateBrain = make.call("kori", 600.0)
	var b: MateBrain = make.call("ember", 1000.0)
	a.walk_to(1400.0)
	b.walk_to(200.0)
	var seen := {"worst": -INF, "passed": false}
	var push := _crowd_run([a, b], 5.0, func() -> void:
		seen["worst"] = maxf(seen["worst"], MateCrowd.overlap(a, b))
		if a.foot_x >= b.foot_x:
			seen["passed"] = true)
	_check(not seen["passed"], "two mates walking into each other never walk through")
	_check(seen["worst"] < 0.05 * h, "they only touch before turning round or stopping (overlapping %.1f px at most)" % seen["worst"])
	_check(MateCrowd.overlap(a, b) <= 0.0 and a.walking_direction() != 1 and b.walking_direction() != -1,
		"afterwards they are apart, and neither is still walking into the other")
	_check(push < 1.0, "walking mates are hardly pushed at all (%.2f px a frame at most)" % push)

	# A mate walking into one that stands still: it turns round (or stops), and the other wobbles.
	a = make.call("kori", 700.0)
	b = make.call("pebble", 900.0)
	a.walk_to(1500.0)
	seen = {"lean": 0.0}
	_crowd_run([a, b], 3.0, func() -> void: seen["lean"] = maxf(seen["lean"], absf(b.body.lean)))
	_check(a.walking_direction() != 1 and MateCrowd.overlap(a, b) <= 0.0 and a.foot_x < b.foot_x,
		"a mate that walks into another turns round or stops")
	_check(seen["lean"] > 2.0, "and the one it bumped into wobbles (leaning %.1f degrees)" % seen["lean"])

	# Two mates standing on top of each other are eased apart: smoothly, on the floor, then still.
	a = make.call("kori", 800.0)
	b = make.call("pebble", 805.0)
	seen = {"floor": true}
	push = _crowd_run([a, b], 2.0, func() -> void:
		if a.foot_y != a.floor_y or b.foot_y != b.floor_y:
			seen["floor"] = false)
	var rest_a := a.foot_x
	var rest_b := b.foot_x
	var rested := _crowd_run([a, b], 2.0)
	_check(MateCrowd.overlap(a, b) <= 0.0 and a.foot_x < 800.0 and b.foot_x > 805.0, "two mates in the same spot are eased apart, each to its own side")
	_check(push <= MateCrowd.EASE_SPEED * frame + 0.001, "smoothly: never more than %.1f px a frame (%.2f)" % [MateCrowd.EASE_SPEED * frame, push])
	_check(seen["floor"], "and never off the floor")
	_check(rested == 0.0 and a.foot_x == rest_a and b.foot_x == rest_b, "once apart they keep still: no jitter")

	# Mates exactly on top of each other part the same way every time, the first to the left.
	a = make.call("remix", 900.0)
	b = make.call("remix", 900.0)
	_crowd_run([a, b], 2.0)
	_check(a.foot_x < 900.0 and b.foot_x > 900.0 and MateCrowd.overlap(a, b) <= 0.0, "mates in exactly the same place part too")

	# Four in a row, each pressed against the next: they are eased apart without the ones in the
	# middle being pushed one way and the other on alternate frames.
	for fps: float in [60.0, 30.0]:
		var row: Array[MateBrain] = [make.call("ember", 0.0, 260.0), make.call("kori", 0.0), make.call("pebble", 0.0, 90.0), make.call("lark", 0.0, 167.0)]
		var row_x := 800.0
		for k in range(row.size()):
			if k > 0:
				row_x += MateCrowd.half_width(row[k - 1]) + MateCrowd.half_width(row[k]) - 6.0  # (6 px of overlap)
			row[k].place(row_x, row[k].floor_y)
		var last_move := [0.0, 0.0, 0.0, 0.0]
		var row_was := [row[0].foot_x, row[1].foot_x, row[2].foot_x, row[3].foot_x]
		seen = {"turns": 0}
		_crowd_run(row, 4.0, func() -> void:
			for k in range(row.size()):
				var moved: float = row[k].foot_x - row_was[k]
				if moved * last_move[k] < 0.0 and absf(moved) > 0.001:
					seen["turns"] += 1
				if absf(moved) > 0.001:
					last_move[k] = moved
				row_was[k] = row[k].foot_x, fps)
		var parted := true
		for k in range(row.size() - 1):
			parted = parted and MateCrowd.overlap(row[k], row[k + 1]) <= 0.0
		_check(parted and seen["turns"] <= 4,
			"four mates in a row, each pressed against the next, are eased apart without being pushed back and forth (%d turns, at %d frames a second)" % [seen["turns"], fps])

	# Up against the screen edges.
	a = make.call("kori", 0.0)
	b = make.call("ember", 0.0)
	a.place(a.min_x(), a.floor_y)
	b.place(a.min_x() + 5.0, b.floor_y)
	seen = {"edge": true}
	_crowd_run([a, b], 2.0, func() -> void:
		if a.foot_x < a.min_x() - 0.001 or b.foot_x < b.min_x() - 0.001:
			seen["edge"] = false)
	_check(seen["edge"] and MateCrowd.overlap(a, b) <= 0.0 and b.foot_x > a.foot_x,
		"a mate against the screen edge is never pushed through it: the other one moves instead")
	a = make.call("kori", 1500.0)
	b = make.call("ember", 1500.0)
	var c: MateBrain = make.call("pebble", 1500.0)
	for each: MateBrain in [a, b, c]:
		each.right_x = 1600.0
		each.left_x = 1300.0  # (too narrow for all three)
	seen = {"edge": true}
	_crowd_run([a, b, c], 3.0, func() -> void:
		for each: MateBrain in [a, b, c]:
			if each.foot_x < each.min_x() - 0.001 or each.foot_x > each.max_x() + 0.001 or each.foot_y != each.floor_y:
				seen["edge"] = false)
	_check(seen["edge"], "three mates squeezed onto a screen too small for them stay inside it, on the floor")

	# Thrown into a mate that is standing still.
	a = make.call("kori", 1000.0)
	b = make.call("ember", 500.0)
	b.place(500.0, a.floor_y - 0.6 * h)
	b.drop(12.0 * h, 0.0)
	seen = {"back": false, "hop": false, "lean": 0.0, "floor": true}
	_crowd_run([a, b], 3.0, func() -> void:
		if b.state == MateBrain.State.FALL and b.velocity().x < 0.0:
			seen["back"] = true
		if b.state == MateBrain.State.FALL and b.velocity().y < 0.0:
			seen["hop"] = true
		seen["lean"] = maxf(seen["lean"], absf(a.body.lean))
		if a.foot_y != a.floor_y:
			seen["floor"] = false)
	_check(seen["back"] and seen["hop"], "a thrown mate that hits another bounces back off it, with a little hop")
	_check(a.foot_x > 1000.0 + 0.1 * h and seen["lean"] > 2.0 and seen["floor"],
		"the one it hit slides back along the floor (%.0f px) and wobbles" % (a.foot_x - 1000.0))
	_check(b.on_floor() and b.foot_x < a.foot_x and MateCrowd.overlap(a, b) <= 0.0, "and the thrown one lands beside it")
	var first := Vector2(b.foot_x, a.foot_x)

	# The same again gives the same result: nothing in it is left to chance.
	a = make.call("kori", 1000.0)
	b = make.call("ember", 500.0)
	b.place(500.0, a.floor_y - 0.6 * h)
	b.drop(12.0 * h, 0.0)
	_crowd_run([a, b], 3.0)
	_check(Vector2(b.foot_x, a.foot_x) == first, "the same throw always ends the same way")

	# Thrown as hard as can be, at a low frame rate: never through the other.
	a = make.call("ember", 1000.0)
	b = make.call("ember", 300.0)
	b.place(300.0, a.floor_y - 0.5 * h)
	b.drop(26.0 * h, 0.0)
	seen = {"through": false}
	_crowd_run([a, b], 2.0, func() -> void:
		if b.foot_x > a.foot_x:
			seen["through"] = true, 20.0)
	_check(not seen["through"], "a mate thrown as hard as it can be, at 20 frames a second, still does not go through")

	# Dropped on another's head.
	a = make.call("kori", 1000.0)
	b = make.call("ember", 1010.0)
	b.place(1010.0, 400.0)
	b.drop()
	seen = {"squash": 1.0}
	_crowd_run([a, b], 3.0, func() -> void: seen["squash"] = minf(seen["squash"], a.body.scale_y))
	_check(b.on_floor() and b.foot_x > a.foot_x and MateCrowd.overlap(a, b) <= 0.0,
		"a mate dropped on another's head bounces off and lands beside it, on the side it was nearer")
	_check(seen["squash"] < 0.95 and is_equal_approx(a.foot_x, 1000.0), "the one underneath is squashed, but stays where it was")

	# Dropped gently, from just above another's head (let go of while held there): it sits on the
	# head and slides off, instead of sinking through the other's body.
	var top := 1040.0 - MateCrowd.BODY_HEIGHT * h
	var sank := func(flier: MateBrain, under: MateBrain, deepest: Dictionary) -> void:
		if flier.state == MateBrain.State.FALL and absf(flier.foot_x - under.foot_x) < MateCrowd.half_width(flier) + MateCrowd.half_width(under):
			deepest["deep"] = maxf(deepest["deep"], (flier.foot_y - top) / h)
	a = make.call("kori", 1000.0)
	b = make.call("ember", 1000.0)
	b.place(1000.0, top - 0.1 * h)
	b.drop()
	seen = {"deep": 0.0}
	_crowd_run([a, b], 3.0, func() -> void: sank.call(b, a, seen))
	_check(seen["deep"] <= 0.15, "a mate dropped gently onto another's head never sinks into it (%.2f of its height at most)" % seen["deep"])
	_check(b.on_floor() and MateCrowd.overlap(a, b) <= 0.0 and a.foot_x == 1000.0 and a.foot_y == a.floor_y,
		"it slides off the head and lands beside it, and the one underneath stays where it was")
	# The same, with a third mate standing on the side it was nearer: it slides off the other way.
	a = make.call("kori", 1000.0)
	b = make.call("ember", 1010.0)
	c = make.call("pebble", 0.0)
	var c_at := 1000.0 + MateCrowd.half_width(a) + MateCrowd.half_width(c) + 0.15 * h
	c.place(c_at, c.floor_y)
	b.place(1010.0, top - 0.1 * h)
	b.drop()
	seen = {"deep": 0.0}
	_crowd_run([a, b, c], 3.0, func() -> void: sank.call(b, a, seen))
	_check(seen["deep"] <= 0.15 and b.on_floor() and b.foot_x < a.foot_x and MateCrowd.overlap(a, b) <= 0.0
		and c.foot_x == c_at and a.foot_x == 1000.0, "with a mate in the way on the side it was nearer, it slides off the other side")
	# With mates close by on both sides there is nowhere to slide to: it comes down where it is,
	# and they make room for it on the floor.
	a = make.call("kori", 1000.0)
	b = make.call("ember", 1000.0)
	c = make.call("pebble", c_at)
	var d: MateBrain = make.call("pebble", 2000.0 - c_at)
	b.place(1000.0, top - 0.1 * h)
	b.drop()
	seen = {"air": 0}
	_crowd_run([a, b, c, d], 4.0, func() -> void:
		if b.state == MateBrain.State.FALL:
			seen["air"] += 1)
	_check(b.on_floor() and seen["air"] < 60 and MateCrowd.overlap(a, b) <= 0.0 and MateCrowd.overlap(b, c) <= 0.0
		and MateCrowd.overlap(a, d) <= 0.0 and MateCrowd.overlap(b, d) <= 0.0,
		"with no room on either side it comes down at once (%.2f s), and the others make room for it" % (seen["air"] / 60.0))
	# In a room too small for them all (as on a phone), let go of just above the tallest one's head:
	# once it has come down into it, it is not bounced off it again, nor from head to head.
	var tall: MateBrain = make.call("ember", 156.0, 260.0)
	b = make.call("kori", 202.0)
	c = make.call("pebble", 259.0, 94.0)
	d = make.call("lark", 342.0, 167.0)
	for each: MateBrain in [tall, b, c, d]:
		each.right_x = 412.0
	b.place(202.0, tall.floor_y - MateCrowd.BODY_HEIGHT * 260.0 - 0.1 * h)
	b.drop()
	seen = {"air": 0}
	_crowd_run([b, c, tall, d], 4.0, func() -> void:
		if b.state == MateBrain.State.FALL:
			seen["air"] += 1)
	_check(b.on_floor() and seen["air"] < 1.5 * 60, "in a room too small for them all, one let go of just above another's head is down in %.2f s" % (seen["air"] / 60.0))
	_check_gentle_drops(make)
	_check_tight_slots(make)
	_check_throws_over_heads(make)
	_check_throws_past_corners(make)
	_check_throws_along_heads(make)
	_check_slow_throws_on_heads(make)
	_check_bounces_into_slots(make)
	_check_throws_onto_walkers(make)
	_check_every_buddy_bumps(library, drawn, shapes, clock, conductor, settings)

	# Dropped onto two mates with no room between them (a phone-sized room): it must not keep
	# bouncing from head to head, but come down and have them make room.
	a = make.call("kori", 150.0)
	b = make.call("ember", 180.0)
	c = make.call("pebble", 312.0)
	for each: MateBrain in [a, b, c]:
		each.right_x = 412.0
	b.place(180.0, b.floor_y - 500.0)
	b.drop()
	seen = {"air": 0, "edge": true}
	_crowd_run([a, b, c], 4.0, func() -> void:
		if b.state == MateBrain.State.FALL:
			seen["air"] += 1
		for each: MateBrain in [a, b, c]:
			if each.foot_x < each.min_x() - 0.001 or each.foot_x > each.max_x() + 0.001:
				seen["edge"] = false)
	_check(b.on_floor() and seen["air"] < 2.5 * 60 and seen["edge"],
		"one dropped where there is no room comes down within 2.5 seconds (%.2f), inside the room" % (seen["air"] / 60.0))
	_check(MateCrowd.overlap(a, b) <= 0.0 and MateCrowd.overlap(b, c) <= 0.0 and a.foot_x < b.foot_x and b.foot_x < c.foot_x,
		"and the others make room for it")

	# Thrown at a mate that stands by the screen edge, from the edge side: no hovering in between.
	a = make.call("kori", 120.0)
	b = make.call("ember", 64.0)
	b.place(64.0, b.floor_y - 0.4 * h)
	b.drop(3.0 * h, 0.0)
	seen = {"air": 0}
	_crowd_run([a, b], 2.0, func() -> void:
		if b.state == MateBrain.State.FALL:
			seen["air"] += 1)
	_check(b.on_floor() and seen["air"] < 0.6 * 60 and MateCrowd.overlap(a, b) <= 0.0 and b.foot_x >= b.min_x(),
		"one caught between the screen edge and another mate comes straight down, and the other makes room")

	# Two in the air.
	a = make.call("kori", 600.0)
	b = make.call("ember", 1100.0)
	a.place(600.0, 500.0)
	b.place(1100.0, 500.0)
	a.drop(10.0 * h, -2.0 * h)
	b.drop(-10.0 * h, -2.0 * h)
	seen = {"turned": false}
	_crowd_run([a, b], 3.0, func() -> void:
		if a.state == MateBrain.State.FALL and a.velocity().x < 0.0:
			seen["turned"] = true)
	_check(seen["turned"] and a.foot_x < b.foot_x and MateCrowd.overlap(a, b) <= 0.0, "two mates thrown at each other bounce apart in mid-air")

	# Different sizes.
	a = make.call("kori", 800.0, 300.0)
	b = make.call("kori", 820.0, 100.0)
	_crowd_run([a, b], 3.0)
	var big := absf(a.foot_x - 800.0)
	var small := absf(b.foot_x - 820.0)
	_check(MateCrowd.overlap(a, b) <= 0.0 and big < small * 0.5, "the bigger mate gives way less (%.0f px against %.0f)" % [big, small])

	# Carried by the mouse: pushes the others aside, and is not moved itself.
	a = make.call("kori", 600.0)
	b = make.call("ember", 1000.0)
	c = make.call("pebble", 1400.0)
	a.begin_drag()
	var held := true
	var crowd: Array[MateBrain] = [a, b, c]
	for i in range(90):
		var to := Vector2(600.0 + 6.0 * i, a.floor_y - 0.1 * h)
		a.drag_to(to.x, to.y)
		for each in crowd:
			each.update(1.0 / 60.0)
		MateCrowd.step(crowd, 1.0 / 60.0)
		if Vector2(a.foot_x, a.foot_y) != to:
			held = false
	_check(held, "a mate carried by the mouse is never moved by the others")
	_check(b.foot_x > 1150.0 and MateCrowd.overlap(a, b) < 0.15 * h, "it pushes the others aside as it goes (to %.0f)" % b.foot_x)
	a.end_drag()
	# Carried quickly right across another: that one is swept along the way it goes, not shoved
	# one way and then straight back the other once its middle is passed.
	a = make.call("kori", 300.0)
	b = make.call("ember", 900.0)
	var swept := _carry_through([a, b] as Array[MateBrain], 1500.0, 20.0)
	_check(swept["back"] == 0 and b.foot_x > 900.0, "a mate carried quickly right across another sweeps it along, never back and forth (%d turns)" % swept["back"])
	# Pushing a big mate into a small one: the big one pushes the small one on just as quickly, and
	# is never shoved right through it.
	for pace in [4.0, 8.0]:
		a = make.call("kori", 300.0)
		b = make.call("ember", 700.0, 260.0)
		c = make.call("pebble", 830.0, 90.0)
		var shoved := _carry_through([a, b, c] as Array[MateBrain], 1400.0, pace)
		var reach := MateCrowd.half_width(b) + MateCrowd.half_width(c)
		_check(not shoved["passed"] and shoved["worst"] < 0.5 * reach and b.foot_x < c.foot_x,
			"a mate carried at %d heights a second shoves a big mate into a small one without pushing it through (overlapping %.0f px of %.0f)" % [pace, shoved["worst"], reach])

	# Dancers in the dance party are only nudged, so the dance goes on as it was.
	conductor.set_party(true)
	a = make.call("kori", 800.0)
	b = make.call("ember", 830.0)
	push = _crowd_run([a, b], 2.0)
	_check(a.in_party() and b.in_party(), "two mates dancing in the party, overlapping, keep dancing")
	_check(push > 0.0 and push <= MateCrowd.EASE_SPEED * MateCrowd.PARTY_GIVE * frame + 0.001,
		"and are only nudged apart (%.2f px a frame at most)" % push)
	conductor.set_party(false)

	# Different screens.
	a = make.call("kori", 1000.0)
	b = make.call("ember", 1000.0)
	b.left_x = 500.0  # (another monitor that happens to overlap this one's area)
	b.right_x = 2420.0
	_crowd_run([a, b], 1.0)
	_check(not MateCrowd.same_place(a, b) and a.foot_x == 1000.0 and b.foot_x == 1000.0, "mates on different screens never meet")

	_check_crowd_wandering(make, settings, h)

	# The switch.
	settings.collide = false
	a = make.call("kori", 600.0)
	b = make.call("ember", 1000.0)
	a.walk_to(1400.0)
	b.walk_to(200.0)
	_crowd_run([a, b], 4.0)
	_check(a.foot_x > b.foot_x, "with the switch off, mates walk straight through each other")
	settings.collide = true

	# Nothing breaks, whatever it is given.
	var odd: Array[MateBrain] = [make.call("kori", 50.0), null, make.call("ember", 50.0), make.call("pebble", 50.0, 1.0)]
	for each in odd:
		if each != null:
			each.left_x = 0.0
			each.right_x = 60.0  # narrower than a mate
	MateCrowd.step(odd, 0.0)
	MateCrowd.step(odd, NAN)
	MateCrowd.step(odd, 50.0)
	MateCrowd.step([] as Array[MateBrain], 1.0 / 60.0)
	_crowd_run(odd, 2.0)
	odd[0].place(30.0, 500.0)
	odd[0].drop(NAN, INF)
	odd[2].place(30.0, 500.0)
	odd[2].drop(-5.0 * h, 0.0)
	odd[3].place(30.0, 500.0)
	odd[3].drop(5.0 * h, -3.0 * h)
	_crowd_run(odd, 2.0)
	var finite := true
	for each in odd:
		if each != null and not (is_finite(each.foot_x) and is_finite(each.foot_y) and each.velocity().is_finite()):
			finite = false
	_check(finite, "no NaN: no time at all, a NaN or huge frame, a NaN throw, a missing mate, a screen narrower than a mate, a 1-pixel mate")

	# It costs next to nothing.
	var four: Array[MateBrain] = [make.call("kori", 300.0), make.call("ember", 420.0), make.call("pebble", 900.0), make.call("lark", 1500.0)]
	var started := Time.get_ticks_usec()
	for i in range(2000):
		MateCrowd.step(four, 1.0 / 60.0)
	var each_step := (Time.get_ticks_usec() - started) / 2000.0
	_check(each_step < 200.0, "four mates take %.1f microseconds a frame" % each_step)
	library.close_all()


## Mates never walk through each other, so each wanders along its own stretch of floor, up to its
## neighbours: it is told where that ends, picks somewhere along it, and never sets off only to be
## stopped. [param make] makes a mate as in _test_mate_collisions, [param h] pixels tall.
func _check_crowd_wandering(make: Callable, settings: AppSettings, h: float) -> void:
	var step := 1.0 / 60.0
	var a: MateBrain = make.call("kori", 400.0)
	var b: MateBrain = make.call("ember", 900.0)
	var c: MateBrain = make.call("pebble", 1500.0)
	var lone: MateBrain = make.call("lark", 900.0)
	lone.left_x = 1920.0  # (on the next screen)
	lone.right_x = 3840.0
	MateCrowd.step([a, b, c, lone] as Array[MateBrain], step)
	var room := func(p: MateBrain, q: MateBrain) -> float:
		return MateCrowd.half_width(p) + MateCrowd.half_width(q) + MateCrowd.GAP * h
	_check(absf(b.free_span().x - (400.0 + room.call(a, b))) < 0.01 and absf(b.free_span().y - (1500.0 - room.call(b, c))) < 0.01
		and a.free_span() == Vector2(a.min_x(), 900.0 - room.call(a, b)) and c.free_span().y == c.max_x(),
		"each mate on the floor is told the stretch of floor it can walk along: up to its neighbours, or the screen edge")
	_check(lone.free_span() == Vector2(lone.min_x(), lone.max_x()), "a mate alone on its screen has all of it")
	for i in range(roundi(MateBrain.FREE_SPAN_LIFE / step) + 1):
		b.update(step)
	_check(b.free_span() == Vector2(b.min_x(), b.max_x()), "once the mates stop bumping into each other (switched off), the whole screen is free again")

	# With gravity off, a mate let go of in mid-air stays there, and is in nobody's way on the floor.
	settings.gravity = false
	a = make.call("kori", 300.0)
	b = make.call("ember", 0.0)
	b.place(700.0, 300.0)
	c = make.call("pebble", 0.0)
	c.place(1300.0, 300.0)
	MateCrowd.step([a, b, c] as Array[MateBrain], step)
	_check(a.free_span() == Vector2(a.min_x(), a.max_x()) and b.free_span().x == b.min_x(),
		"with gravity off, a mate parked in mid-air leaves the whole floor below it free for one standing there, and the other way round")
	_check(absf(b.free_span().y - (1300.0 - room.call(b, c))) < 0.01, "while two parked at the same height still leave each other room")
	settings.gravity = true

	# A walk the mate chose itself ends where another mate came into the way, without bumping into it.
	a = make.call("kori", 300.0)
	c = make.call("pebble", 1700.0)
	MateCrowd.step([a, c] as Array[MateBrain], step)
	var set_off := a._try_start_walk()
	var goal := a.heading_for()
	_check(set_off and a.state == MateBrain.State.WALK and goal > a.foot_x and goal <= 1700.0 - room.call(a, c) + 0.01,
		"a mate setting off to wander picks a spot along its stretch of floor (%.0f)" % goal)
	b = make.call("ember", goal)  # (just landed there)
	var seen := {"lean": 0.0, "worst": -INF}
	_crowd_run([a, b, c], (goal - a.foot_x) / (MateBrain.WALK_SPEED * h) + 1.0, func() -> void:
		seen["lean"] = maxf(seen["lean"], absf(b.body.lean))
		seen["worst"] = maxf(seen["worst"], MateCrowd.overlap(a, b)))
	_check(a.state != MateBrain.State.WALK and seen["worst"] <= 0.0 and seen["lean"] < 0.5 and a.foot_x < b.foot_x,
		"when another mate turns up where it was going, it stops short of it instead of bumping into it")

	# Three mates wandering for three minutes: no walk is cut short, and each still gets about.
	settings.wander = true
	var roamers: Array[MateBrain] = [make.call("kori", 400.0, h, 1), make.call("ember", 960.0, h, 2), make.call("pebble", 1500.0, h, 3)]
	var walking := [false, false, false]
	var heading := [0.0, 0.0, 0.0]
	var started := [0, 0, 0]
	var lowest := [INF, INF, INF]
	var highest := [-INF, -INF, -INF]
	seen = {"cut": 0, "worst": -INF}
	_crowd_run(roamers, 180.0, func() -> void:
		for k in range(3):
			var mate := roamers[k]
			var now_walking := mate.state == MateBrain.State.WALK
			if walking[k] and ((now_walking and mate.heading_for() != heading[k])
					or (not now_walking and absf(mate.foot_x - heading[k]) > 1.0)):
				seen["cut"] += 1
			if now_walking and not walking[k]:
				started[k] += 1
			walking[k] = now_walking
			heading[k] = mate.heading_for()
			lowest[k] = minf(lowest[k], mate.foot_x)
			highest[k] = maxf(highest[k], mate.foot_x)
			for m in range(k + 1, 3):
				seen["worst"] = maxf(seen["worst"], MateCrowd.overlap(mate, roamers[m])))
	var roamed := true
	for k in range(3):
		if started[k] < 3 or highest[k] - lowest[k] < h:
			roamed = false
	_check(seen["cut"] == 0 and seen["worst"] <= 0.0, "three mates wandering for three minutes never walk into each other: no walk is cut short (%d)" % seen["cut"])
	_check(roamed, "and each still gets about (walks %s, across %s px)" % [started, range(3).map(func(k: int) -> int: return roundi(highest[k] - lowest[k]))])

	# Hemmed in, between a screen edge and the others: a mate turns round instead of setting off.
	var packed: Array[MateBrain] = [make.call("kori", 0.0, h, 4), make.call("ember", 0.0, h, 5), make.call("pebble", 0.0, h, 6)]
	var x := packed[0].min_x()
	for k in range(3):
		if k > 0:
			x += room.call(packed[k - 1], packed[k]) + 0.2 * h
		packed[k].place(x, packed[k].floor_y)
	for mate in packed:
		mate.right_x = x + MateBrain.EDGE_MARGIN * h  # (the last one stands at the right-hand edge)
	var facing := [packed[0].facing, packed[1].facing, packed[2].facing]
	seen = {"walked": false, "turned": 0, "worst": -INF}
	_crowd_run(packed, 60.0, func() -> void:
		for k in range(3):
			if packed[k].state == MateBrain.State.WALK:
				seen["walked"] = true
			if packed[k].facing != facing[k]:
				seen["turned"] += 1
				facing[k] = packed[k].facing
		seen["worst"] = maxf(seen["worst"], maxf(MateCrowd.overlap(packed[0], packed[1]), MateCrowd.overlap(packed[1], packed[2]))))
	_check(not seen["walked"] and seen["turned"] >= 3 and seen["worst"] <= 0.0,
		"mates hemmed in with no room to wander turn round to look about instead (%d times in a minute), and never set off" % seen["turned"])
	settings.wander = false

	# Throwing one over the others changes their order.
	a = make.call("kori", 900.0)
	b = make.call("ember", 600.0)
	b.place(600.0, b.floor_y - 0.5 * h)
	b.drop(8.0 * h, -9.0 * h)
	_crowd_run([a, b], 3.0)
	_check(b.on_floor() and b.foot_x > a.foot_x and MateCrowd.overlap(a, b) <= 0.0, "a mate thrown over another lands on its far side: the order changes")
	a = make.call("kori", 900.0)
	b = make.call("ember", 600.0)
	b.begin_drag()
	var pairs: Array[MateBrain] = [a, b]
	for i in range(61):
		var t := i / 60.0
		b.drag_to(600.0 + 600.0 * t, b.floor_y - 1.4 * h * sin(PI * t))
		for each in pairs:
			each.update(step)
		MateCrowd.step(pairs, step)
	b.end_drag()
	_crowd_run(pairs, 1.0)
	_check(b.on_floor() and b.foot_x > a.foot_x and MateCrowd.overlap(a, b) <= 0.0 and absf(a.foot_x - 900.0) < 1.0,
		"and so does carrying one over another's head and putting it down on the far side")


## A mate let go of gently, just above another's head, where there is only just room beside it:
## by a screen edge (the one underneath 0 to 10 px from where the other only just fits beside it),
## or over a gap between two mates 0 to 30 px wider than it. At 60 and at 30 frames a second it
## must slide off and drop into the room: on the floor within 1.5 seconds, touching nobody, instead
## of sliding back and forth over the gap for ever. [param make] makes a mate as in
## _test_mate_collisions. Also: one thrown sideways into another just below the top of its head
## bounces off its side instead of being lifted onto the head; one let go of on the head of a mate
## walking its way comes down beside it instead of being carried along; one sliding off towards
## room that has just been taken comes down where it is; and one coming down beside a mate walking
## into it is not kept in the air by a little hop every frame.
func _check_gentle_drops(make: Callable) -> void:
	var pairs := [["kori", 150.0, "ember", 150.0], ["pebble", 90.0, "ember", 260.0], ["ember", 150.0, "kori", 150.0],
			["lark", 167.0, "pebble", 90.0], ["rowan", 150.0, "sherlock", 150.0]]
	var trios := [["kori", 150.0, "ember", 260.0, "lark", 167.0], ["kori", 150.0, "ember", 150.0, "pebble", 90.0],
			["rowan", 150.0, "kori", 150.0, "sherlock", 150.0]]
	for fps: float in [60.0, 30.0]:
		var by_edge := {"runs": 0, "bad": 0, "air": 0.0}
		for pair: Array in pairs:
			for side in [1, -1]:
				for gap in range(11):
					var under: MateBrain = make.call(pair[0], 0.0, pair[1], 1)
					var flier: MateBrain = make.call(pair[2], 0.0, pair[3], 2)
					var reach := MateCrowd.half_width(under) + MateCrowd.half_width(flier)
					var x := flier.max_x() - reach - gap if side > 0 else flier.min_x() + reach + gap
					under.place(x, under.floor_y)
					_drop_on_head(by_edge, [under, flier] as Array[MateBrain], x + side * 0.3 * reach, fps)
		_check(by_edge["bad"] == 0, "a mate let go of just above another's head by a screen edge, with only just room beside it, is on the floor beside it within 1.5 s, at %d frames a second (%d of %d runs not; %.2f s at worst)"
			% [fps, by_edge["bad"], by_edge["runs"], by_edge["air"]])
		var by_gap := {"runs": 0, "bad": 0, "air": 0.0}
		for trio: Array in trios:
			for wider in range(31):
				var a: MateBrain = make.call(trio[0], 800.0, trio[1], 1)
				var flier: MateBrain = make.call(trio[2], 0.0, trio[3], 2)
				var c: MateBrain = make.call(trio[4], 0.0, trio[5], 3)
				var reach := MateCrowd.half_width(a) + MateCrowd.half_width(flier)
				c.place(800.0 + reach + MateCrowd.half_width(c) + MateCrowd.half_width(flier) + wider, c.floor_y)
				_drop_on_head(by_gap, [a, flier, c] as Array[MateBrain], 800.0 + 0.3 * reach, fps)
		_check(by_gap["bad"] == 0, "and one let go of above a mate next to a gap 0 to 30 px wider than it drops into the gap (or off the other side) within 1.5 s, at %d frames a second (%d of %d runs not; %.2f s at worst)"
			% [fps, by_gap["bad"], by_gap["runs"], by_gap["air"]])

	# Thrown sideways, hardly falling, into another a tenth of its height below the top of its head.
	var seen := {}
	for fps: float in [60.0, 30.0]:
		var other: MateBrain = make.call("kori", 1000.0)
		var drifter: MateBrain = make.call("kori", 0.0)
		var top := other.floor_y - MateCrowd.BODY_HEIGHT * other.height
		var speed := 4.0 * drifter.height
		drifter.place(1000.0 - MateCrowd.half_width(other) - MateCrowd.half_width(drifter) - 0.5 * speed / fps, top + 15.0)
		drifter.drop(speed, 0.0)
		seen = {"on_head": false}
		_crowd_run([other, drifter] as Array[MateBrain], 1.5, func() -> void:
			if MateCrowd.overlap(other, drifter) > 0.0 and drifter.foot_y <= top + 1.0:
				seen["on_head"] = true, fps)
		_check(not seen["on_head"] and drifter.on_floor() and MateCrowd.overlap(other, drifter) <= 0.0,
			"a mate thrown sideways into another, just below the top of its head, bounces off its side instead of being lifted up onto the head (at %d frames a second)" % fps)

	for fps: float in [60.0, 30.0]:
		# Let go of gently on the head of one walking the way it slides off: put down beside it, it
		# falls straight on from there, instead of being walked back into and carried along on top.
		var walker: MateBrain = make.call("ember", 600.0, 260.0)
		var rider: MateBrain = make.call("lark", 0.0, 167.0)
		walker.walk_to(1500.0)
		var riding := MateCrowd.half_width(walker) + MateCrowd.half_width(rider)
		rider.place(600.0 + 0.3 * riding, walker.floor_y - MateCrowd.BODY_HEIGHT * walker.height - 0.05 * walker.height)
		rider.drop()
		seen = {"air": 0, "off_at": INF, "lifted": false, "walking": false}
		_crowd_run([walker, rider] as Array[MateBrain], 3.0, func() -> void:
			if rider.state == MateBrain.State.FALL:
				seen["air"] += 1
				# (Once it is off the head, it should only ever go down.)
				if MateCrowd.overlap(walker, rider) <= 0.0 and seen["off_at"] == INF:
					seen["off_at"] = rider.foot_y
				seen["lifted"] = seen["lifted"] or (seen["off_at"] < INF and rider.foot_y < seen["off_at"] - 0.01)
				seen["walking"] = walker.walking_direction() == 1, fps)
		_check(rider.on_floor() and seen["air"] < 1.5 * fps and MateCrowd.overlap(walker, rider) <= 0.0,
			"one let go of on the head of a mate walking the way it slides off comes down beside it in %.2f s, at %d frames a second" % [seen["air"] / fps, fps])
		_check(seen["off_at"] < INF and not seen["lifted"] and not seen["walking"],
			"once off the head it is never lifted back onto it, and the walker, walking into it, stops or turns round before it lands (at %d frames a second)" % fps)

		# Sliding off a head towards room that is no longer there (another mate has just come too
		# close, closing the gap by less than a pixel, or by 3 px): it comes down where it is, instead
		# of sliding on into the mate beyond.
		for slightly: bool in [true, false]:
			var below: MateBrain = make.call("pebble", 0.0, 90.0)
			below.place(below.min_x(), below.floor_y)
			var slider: MateBrain = make.call("kori", 0.0)
			var beyond: MateBrain = make.call("lark", 0.0, 167.0, 3)
			# (Too narrow for it, only just or by 3 px: a slot it only just fits into would still be
			# room for it.)
			var beyond_at := MateCrowd._spot_beside(slider, below, 1) + MateCrowd.half_width(slider) + MateCrowd.half_width(beyond) - 3.0
			if not slightly:
				beyond_at = below.foot_x + MateCrowd.half_width(below) + 2.0 * MateCrowd.half_width(slider) + MateCrowd.half_width(beyond) - 3.0
			var narrower := 2.0 * MateCrowd.half_width(slider) - (beyond_at - MateCrowd.half_width(beyond) - below.foot_x - MateCrowd.half_width(below))
			beyond.place(beyond_at, beyond.floor_y)
			beyond.sit()
			slider.place(below.foot_x + 0.4 * (MateCrowd.half_width(slider) + MateCrowd.half_width(below)), below.floor_y - MateCrowd.BODY_HEIGHT * below.height)
			slider.drop(MateCrowd.SLIDE_OFF * slider.height, 0.0)  # (as if it had been sliding off that way)
			seen = {"knocked": 0.0}
			_crowd_run([below, slider, beyond] as Array[MateBrain], 1.5, func() -> void:
				if slider.state == MateBrain.State.FALL:
					seen["knocked"] = maxf(seen["knocked"], maxf(absf(beyond.body.lean), absf(beyond.foot_x - beyond_at))), fps)
			_check(slider.on_floor() and seen["knocked"] == 0.0,
				"one sliding off a head towards room that has just been taken comes down where it is, and never knocks the mate beyond (at %d frames a second; the room %.1f px too narrow)" % [fps, narrower])

		# Coming down beside a mate that walks into it, against another: it is pushed aside and comes
		# down, rather than hovering on a little hop every frame; and the walker stops or turns round.
		var pusher: MateBrain = make.call("pebble", 48.0, 90.0)
		var faller: MateBrain = make.call("kori", 0.0)
		var wall: MateBrain = make.call("lark", 0.0, 167.0, 3)
		var fall_x := 48.0 + MateCrowd.half_width(pusher) + MateCrowd.half_width(faller) + 1.0
		wall.place(fall_x + MateCrowd.half_width(faller) + MateCrowd.half_width(wall) + 1.0, wall.floor_y)
		wall.sit()
		faller.place(fall_x, 960.0)
		faller.drop()
		pusher.walk_to(600.0)
		seen = {"air": 0, "rose": false, "walking": false}
		_crowd_run([pusher, faller, wall] as Array[MateBrain], 2.0, func() -> void:
			if faller.state == MateBrain.State.FALL:
				seen["air"] += 1
				seen["rose"] = seen["rose"] or faller.velocity().y < 0.0
				seen["walking"] = pusher.walking_direction() == 1, fps)
		_check(faller.on_floor() and seen["air"] < 0.5 * fps and not seen["rose"] and not seen["walking"],
			"one coming down beside a mate walking into it is down in %.2f s, never hopping, and the walker stops (at %d frames a second)" % [seen["air"] / fps, fps])

	# Let go of a quarter of its height above another's head, it comes down on the head at 2.7 of its
	# heights a second, a little more gently than it would bounce off (MateCrowd.HEAD_BOUNCE_SPEED):
	# it slides off without bouncing, at any frame rate (at a low one it has fallen on past the top
	# by the end of the frame it reached the head in, and is falling faster by then).
	var bounced := []
	for fps: float in [60.0, 30.0, 20.0]:
		var under: MateBrain = make.call("ember", 1000.0, 260.0)
		var dropped: MateBrain = make.call("kori", 0.0)
		dropped.place(1000.0 + 0.3 * (MateCrowd.half_width(under) + MateCrowd.half_width(dropped)),
				under.floor_y - MateCrowd.BODY_HEIGHT * under.height - 0.25 * dropped.height)
		dropped.drop()
		seen = {"rose": false}
		_crowd_run([under, dropped] as Array[MateBrain], 2.0, func() -> void:
			# (Going up while over the head: bounced off it. Once off it, it may bounce on the floor.)
			seen["rose"] = seen["rose"] or (dropped.state == MateBrain.State.FALL and dropped.velocity().y < 0.0
					and MateCrowd.overlap(under, dropped) > 0.0), fps)
		if seen["rose"] or not dropped.on_floor() or MateCrowd.overlap(under, dropped) > 0.0:
			bounced.append("%d" % fps)
	_check(bounced.is_empty(), "a mate let go of a little above another's head comes down on it gently and slides off, never bouncing up, whatever the frame rate (at 60, 30 and 20 frames a second; bounced at %s)"
		% ("none" if bounced.is_empty() else ", ".join(bounced)))

	# Let go of one and two of its heights above the head, it comes down hard and bounces off: as
	# high (within 3 px) at 60, 30, 25 and 20 frames a second, going by how fast it came down on the
	# head rather than how fast it was falling by the end of that frame.
	var peaks := []
	var same := true
	for above: float in [1.0, 2.0]:
		var heights := []
		for fps: float in [60.0, 30.0, 25.0, 20.0]:
			var under: MateBrain = make.call("ember", 1000.0, 260.0)
			var dropped: MateBrain = make.call("kori", 0.0)
			var top := under.floor_y - MateCrowd.BODY_HEIGHT * under.height
			dropped.place(1000.0 + 0.1 * (MateCrowd.half_width(under) + MateCrowd.half_width(dropped)), top - above * dropped.height)
			dropped.drop()
			seen = {"peak": INF, "done": false}
			_crowd_run([under, dropped] as Array[MateBrain], 2.0, func() -> void:
				# (The top of its first bounce: the highest it gets going up, before it comes down again.)
				if seen["done"] or dropped.state != MateBrain.State.FALL:
					return
				if dropped.velocity().y < 0.0:
					seen["peak"] = minf(seen["peak"], dropped.foot_y)
				elif seen["peak"] < INF:
					seen["done"] = true, fps)
			heights.append(top - seen["peak"])
		same = same and heights.max() - heights.min() <= 3.0 and heights.min() > 0.0
		peaks.append("%s px from %d of its heights" % [heights.map(func(px: float) -> int: return roundi(px)), above])
	_check(same, "a mate dropped from higher onto another's head bounces off it as high at any frame rate (%s, at 60, 30, 25 and 20 frames a second)"
		% "; ".join(peaks))


## Lets go of the second of [param mates] just above the first one's head (a twentieth of its
## height), at [param x], and runs them at [param fps] frames a second for two seconds. Counts in
## [param tally] the runs ("runs"), those where it was not on the floor within 1.5 seconds or then
## touched another mate ("bad"), and the longest it was in the air ("air", seconds).
func _drop_on_head(tally: Dictionary, mates: Array[MateBrain], x: float, fps: float) -> void:
	var under := mates[0]
	var flier := mates[1]
	flier.place(x, under.floor_y - MateCrowd.BODY_HEIGHT * under.height - 0.05 * under.height)
	flier.drop()
	var seen := {"air": 0, "touching": false}
	_crowd_run(mates, 2.0, func() -> void:
		if flier.state == MateBrain.State.FALL:
			seen["air"] += 1
		elif flier.on_floor():
			for k in range(mates.size()):
				if mates[k] != flier and MateCrowd.overlap(mates[k], flier) > 0.0:
					seen["touching"] = true, fps)
	var air: float = seen["air"] / fps
	tally["runs"] += 1
	tally["air"] = maxf(tally["air"], air)
	if air > 1.5 or seen["touching"] or not flier.on_floor():
		tally["bad"] += 1


## A mate let go of gently just above another's head, where the slots on both sides of that one are
## only 0 to 9 px wider than it (too narrow for a gap on each side, and no room anywhere else): at
## 60 and at 30 frames a second it must slide off into one of them, never sinking into the head it
## was let go of on, and be on the floor within 1.5 seconds, clear of all three once they have been
## eased apart. [param make] makes a mate as in _test_mate_collisions.
func _check_tight_slots(make: Callable) -> void:
	var rows := [["sherlock", 150.0, "rowan", 150.0, "lark", 167.0, "kori", 150.0],
			["pebble", 90.0, "ember", 260.0, "kori", 150.0, "lark", 167.0]]
	for fps: float in [60.0, 30.0]:
		var seen := {"runs": 0, "bad": 0, "deep": 0.0, "air": 0.0}
		for row: Array in rows:
			for extra in range(10):
				var under: MateBrain = make.call(row[2], 900.0, row[3], 1)
				var flier: MateBrain = make.call(row[6], 0.0, row[7], 2)
				var left: MateBrain = make.call(row[0], 0.0, row[1], 3)
				var right: MateBrain = make.call(row[4], 0.0, row[5], 4)
				var slot := 2.0 * MateCrowd.half_width(flier) + extra
				left.place(900.0 - MateCrowd.half_width(under) - slot - MateCrowd.half_width(left), left.floor_y)
				right.place(900.0 + MateCrowd.half_width(under) + slot + MateCrowd.half_width(right), right.floor_y)
				var top := under.floor_y - MateCrowd.BODY_HEIGHT * under.height
				var reach := MateCrowd.half_width(under) + MateCrowd.half_width(flier)
				flier.place(900.0 + 0.3 * reach, top - 0.05 * under.height)
				flier.drop()
				var mates: Array[MateBrain] = [left, under, flier, right]
				var run := {"air": 0, "deep": 0.0}
				_crowd_run(mates, 4.0, func() -> void:
					if flier.state == MateBrain.State.FALL:
						run["air"] += 1
						# (While it is still well over the head: over a quarter of its width.)
						if MateCrowd.overlap(flier, under) > 0.5 * MateCrowd.half_width(flier):
							run["deep"] = maxf(run["deep"], flier.foot_y - top), fps)
				var apart := true
				for mate: MateBrain in [left, under, right]:
					apart = apart and MateCrowd.overlap(flier, mate) <= 0.0
				seen["runs"] += 1
				seen["deep"] = maxf(seen["deep"], run["deep"])
				seen["air"] = maxf(seen["air"], run["air"] / fps)
				if run["deep"] > 3.0 or run["air"] > 1.5 * fps or not flier.on_floor() or not apart:
					seen["bad"] += 1
		_check(seen["bad"] == 0,
			"one let go of just above a mate with a slot on each side only 0 to 9 px wider than it slides off into one, never more than a few px into the head (%.1f at most), and is down within 1.5 s (%.2f at worst), at %d frames a second (%d of %d runs not)"
			% [seen["deep"], seen["air"], fps, seen["bad"], seen["runs"]])


## A mate thrown at 10 heights a second, just above another's head (the top of the throw 12 or 20 px
## above it, over its middle or a little before it): coming down gently on the head, it skims over
## it and flies on, landing at least a height past the spot beside it, instead of stopping dead in
## mid-air beside it (or being turned round) and dropping straight down, or bouncing back off the
## corner of the head. At a steady 60, 30, 25 and 20 frames a second, and at 30 a second on average
## with frames of 1/60 and 1/20 s in turn (starting with either), as when the computer is busy: a
## throw follows the same arc however long the frames are, so one that clears a head at one rate
## clears it at another, and with uneven frames too. Over a mate 0.83 times as wide as tall (Rowan's
## shape, as fixed here) and over one 1.11 times (one with a cape and a raised sword, say).
## [param make] makes a mate as in _test_mate_collisions.
func _check_throws_over_heads(make: Callable) -> void:
	var rowan: CharacterBase = (make.call("rowan", 1000.0) as MateBrain).get_character()
	var pinned := rowan.aspect_ratio  # (0.83, as fixed in _test_mate_collisions)
	for aspect: float in [pinned, 1.11]:
		# (Steady rates in frames a second; then frame lengths in seconds, taken in turn.)
		for frames: Variant in [60.0, 30.0, 25.0, 20.0, [1.0 / 60.0, 1.0 / 20.0], [1.0 / 20.0, 1.0 / 60.0]]:
			var landed := []
			var short := 0
			var spot := 0.0
			for d: float in [12.0, 20.0]:
				for before_middle: float in [0.4, 0.0]:
					var other: MateBrain = make.call("rowan", 1000.0)
					rowan.aspect_ratio = aspect  # (the same character as every Rowan made here)
					var flier: MateBrain = make.call("kori", 0.0)
					var top := other.floor_y - MateCrowd.BODY_HEIGHT * other.height
					var apex := Vector2(1000.0 - before_middle * (MateCrowd.half_width(other) + MateCrowd.half_width(flier)), top - d)
					# Thrown 0.3 s before the top of the throw.
					var fall := MateBrain.GRAVITY_ACCEL * flier.height
					var speed := 10.0 * flier.height
					flier.place(apex.x - 0.3 * speed, apex.y + 0.5 * fall * 0.3 * 0.3)
					flier.drop(speed, -0.3 * fall)
					var mates: Array[MateBrain] = [other, flier]
					if frames is float:
						_crowd_run(mates, 3.0, Callable(), frames)
					else:
						_crowd_run_frames(mates, 3.0, frames)
					spot = MateCrowd._spot_beside(flier, other, 1)
					landed.append(roundi(flier.foot_x))
					if not flier.on_floor() or flier.foot_x < spot + flier.height:
						short += 1
			var rate: String = "at %d frames a second" % frames if frames is float \
					else "with frames of 1/%d and 1/%d s in turn (30 a second on average)" % [roundi(1.0 / frames[0]), roundi(1.0 / frames[1])]
			_check(short == 0, "a mate thrown at 10 heights a second just above another's head (one %.2f times as wide as tall) flies on, landing at least a height past the spot beside it, %s (landed at %s; the spot is at %d)"
				% [aspect, rate, landed, roundi(spot)])
	rowan.aspect_ratio = pinned


## How far a mate still going up may come in under the corner of another's head and go on over it
## (MateCrowd._rises_over_corner), each aimed to come in from the side on a frame of its own:
## [br]- Kori going along at 8 heights a second and up at 3, its feet 8 px under the top of Rowan's
##   head on a frame of 1/30 s (it would rise 14 px in another): it goes over and lands beyond him,
##   even when the next frame is much shorter (1/60, 1/90 or 1/120 s, as when a frame comes early
##   after a slow one), rather than being stopped or sent back against his side.
## [br]- Kori thrown steeply up (16 heights a second, 4 along) past Ember (260 px), its feet a fifth
##   of her height under the top: too far under it (more than [constant MateCrowd.HEAD_ROOM]), it
##   bounces off her side, though it would rise past the top in another frame.
## [br]- Kori near the top of its throw (going up at 0.3 heights a second, 4 along), its feet 10 px
##   under the top of Ember's head: it would not rise past the top in another frame, so it bounces
##   off her side too, rather than being lifted up onto the head.
## [br][param make] makes a mate as in _test_mate_collisions.
func _check_throws_past_corners(make: Callable) -> void:
	var grazes := []
	var over := true
	var spot := 0.0
	for next_fps: float in [30.0, 60.0, 90.0, 120.0]:
		var other: MateBrain = make.call("rowan", 1000.0)
		var flier: MateBrain = make.call("kori", 0.0)
		var reach := MateCrowd.half_width(other) + MateCrowd.half_width(flier)
		var top := other.floor_y - MateCrowd.BODY_HEIGHT * other.height
		var seen := _throw_at_corner([other, flier] as Array[MateBrain], Vector2(1000.0 - reach + 2.0, top + 8.0),
				Vector2(8.0, -3.0) * flier.height, 30.0, next_fps)
		spot = MateCrowd._spot_beside(flier, other, 1)
		grazes.append("1/%d s: landed at %d, %s" % [next_fps, roundi(flier.foot_x),
				"turned round" if seen["turned"] else "going along at %.1f heights a second at the least" % (seen["slowest"] / flier.height)])
		# (Never slowed to less than half its speed on the way: the air alone takes it down to 7.5.)
		over = over and flier.on_floor() and flier.foot_x > spot and not seen["turned"] and seen["slowest"] > 4.0 * flier.height
	_check(over, "a mate going up that comes in from the side just under the top of a head, and would rise past it in another frame, goes over it and lands beyond, however short the next frame (after a frame of 1/30 s, the next %s; the spot beyond is at %d)"
		% ["; ".join(grazes), roundi(spot)])

	# Too far under the top, or near the top of its throw: it bounces off the side.
	for throw: Array in [[0.2, Vector2(4.0, -16.0), 30.0, "thrown steeply up, its feet a fifth of the other's height under the top"],
			[10.0 / 260.0, Vector2(4.0, -0.3), 60.0, "near the top of its throw, its feet 10 px under the top"]]:
		var other: MateBrain = make.call("ember", 1000.0, 260.0)
		var flier: MateBrain = make.call("kori", 0.0)
		var reach := MateCrowd.half_width(other) + MateCrowd.half_width(flier)
		var top := other.floor_y - MateCrowd.BODY_HEIGHT * other.height
		var seen := _throw_at_corner([other, flier] as Array[MateBrain], Vector2(1000.0 - reach + 2.0, top + throw[0] * other.height),
				throw[1] * flier.height, throw[2], throw[2])
		_check(seen["turned"] and not seen["on_top"] and flier.on_floor() and flier.foot_x < 1000.0 and MateCrowd.overlap(flier, other) <= 0.0,
			"a mate %s, coming in from the side, bounces off it instead of going over the corner (at %d frames a second; %s, landed at %d)"
			% [throw[3], throw[2], "on top of the head at times" if seen["on_top"] else "never on top of the head", roundi(flier.foot_x)])


## Throws the second of [param mates] so that, after one frame of 1/[param fps] s, its feet are at
## [param at], moving at [param speed] (pixels a second), not yet having met the first; then runs
## the two on, bumping them into each other: that frame, one of 1/[param next_fps] s, and then three
## seconds at [param fps]. Returns whether its sideways speed ever turned round while it was in the
## air ("turned"), the slowest it went sideways in the air before that and before it was past the
## first one ("slowest", pixels a second), and whether its feet were ever on or above the top of
## the first one's head while it was over that head ("on_top").
func _throw_at_corner(mates: Array[MateBrain], at: Vector2, speed: Vector2, fps: float, next_fps: float) -> Dictionary:
	var other := mates[0]
	var flier := mates[1]
	var dt := 1.0 / fps
	# (Back one frame: moving at its average speed through the frame, gravity speeding it up and
	# the air slowing it sideways, as in MateBrain._fall_frame.)
	var gravity := MateBrain.GRAVITY_ACCEL * flier.height
	flier.place(at.x - speed.x * dt, at.y - (speed.y - 0.5 * gravity * dt) * dt)
	flier.drop(speed.x / exp(-MateBrain.AIR_DRAG * dt), speed.y - gravity * dt)
	var seen := {"turned": false, "slowest": INF, "on_top": false}
	var top := other.floor_y - MateCrowd.BODY_HEIGHT * other.height
	var reach := MateCrowd.half_width(other) + MateCrowd.half_width(flier)
	var frames := [dt, 1.0 / next_fps]
	for i in range(roundi(3.0 * fps)):
		frames.append(dt)
	for step: float in frames:
		for mate in mates:
			mate.update(step)
		MateCrowd.step(mates, step)
		if flier.state == MateBrain.State.FALL:
			if flier.velocity().x < 0.0:
				seen["turned"] = true
			if not seen["turned"] and flier.foot_x - other.foot_x < reach:
				seen["slowest"] = minf(seen["slowest"], flier.velocity().x)
			if absf(flier.foot_x - other.foot_x) < reach - MateCrowd.TOUCH_SLACK and flier.foot_y <= top + 0.01:
				seen["on_top"] = true
	return seen


## A mate thrown along fast, low over the heads of mates standing close together, at 60 and at 30
## frames a second. With a third standing just beside the one it comes down on (the usual gap
## apart, as mates come to rest) and open floor beyond, it skims over both heads and lands beyond
## the third, instead of being turned round and put down behind the first. In a room packed full,
## with no gap for it anywhere, it comes down at once instead of skimming along the heads. And over
## a long row with the only gap too far along, it rides over heads for no more than a second in
## all ([constant MateCrowd.SKIM_TIME]) and then comes down among them, further along than the
## first (never sent back behind it). Over a short row, where that second runs out while it is over
## the last head with room right beside, it goes on off that head into the room instead of dropping
## through it, riding over heads for no longer than its second and the time it takes to cross two
## more heads at the slide-off speed ([constant MateCrowd.SLIDE_OFF]); and once its second is up,
## one caught by the near corner of a head slides back off it, and one let go of over a head slides
## off it, as with time to spare (_check_late_on_heads).
## [param make] makes a mate as in _test_mate_collisions.
func _check_throws_along_heads(make: Callable) -> void:
	for fps: float in [60.0, 30.0]:
		var landed := []
		var bad := 0
		var beside_at := 0.0
		for vxh: float in [6.0, 10.0]:
			for d: float in [12.0, 20.0]:
				for before_middle: float in [0.8, 0.4]:
					var other: MateBrain = make.call("rowan", 900.0, 150.0, 1)
					var beside: MateBrain = make.call("kori", 0.0, 150.0, 3)
					var flier: MateBrain = make.call("kori", 0.0, 150.0, 2)
					beside_at = MateCrowd._spot_beside(beside, other, 1)
					beside.place(beside_at, beside.floor_y)
					_throw_over(flier, other, vxh, d, before_middle)
					_crowd_run([other, beside, flier] as Array[MateBrain], 3.0, Callable(), fps)
					landed.append(roundi(flier.foot_x))
					if not flier.on_floor() or flier.foot_x <= beside.foot_x or MateCrowd.overlap(flier, beside) > 0.0:
						bad += 1
		_check(bad == 0, "a mate thrown at 6 and 10 heights a second just above another's head, with a third standing just beside it and open floor beyond, skims over both and lands beyond the third, never behind the first (at %d frames a second; landed at %s; the third at %d)"
			% [fps, landed, roundi(beside_at)])

		# A 412 px room packed full (Kori, Rowan and Sherlock from the left edge, 1 px apart): let go
		# of just above the middle one's head, thrown along at 5 heights a second either way.
		var worst := 0.0
		for dir: float in [1.0, -1.0]:
			var room: Array[MateBrain] = [make.call("kori", 0.0, 150.0, 10), make.call("rowan", 0.0, 150.0, 12),
					make.call("sherlock", 0.0, 150.0, 14)]
			var flier: MateBrain = make.call("kori", 0.0, 150.0, 2)
			var x := room[0].min_x()
			for k in range(room.size()):
				if k > 0:
					x += MateCrowd.half_width(room[k - 1]) + MateCrowd.half_width(room[k]) + 1.0
				room[k].place(x, room[k].floor_y)
			room.append(flier)
			for mate in room:
				mate.right_x = 412.0
			flier.place(room[1].foot_x, room[1].floor_y - MateCrowd.BODY_HEIGHT * room[1].height - 0.05 * room[1].height)
			flier.drop(dir * 5.0 * flier.height, 0.0)
			var air := {"frames": 0}
			_crowd_run(room, 3.0, func() -> void:
				if flier.state == MateBrain.State.FALL:
					air["frames"] += 1, fps)
			worst = maxf(worst, air["frames"] / fps)
		_check(worst <= 0.7, "a mate thrown along at 5 heights a second low over the heads in a room packed full comes down where it is within 0.7 s, rather than skimming along the heads (%.2f s at worst, at %d frames a second)"
			% [worst, fps])

		# A long row of ten mates the usual gap apart, with open floor beyond the far end and behind
		# the first: let go of just above the first one's head, thrown along at 3 and 6 heights
		# a second, too slowly to get there in time (even to the last head); and the same with its
		# second over heads already used up. It comes down among them, further along than the first
		# (never sent back behind it, even with the floor there free), and they make room for it.
		var riding := 0.0
		var landed_at := []
		var astray := 0
		for throw: Array in [[3.0, false], [6.0, false], [3.0, true], [6.0, true]]:
			var vxh: float = throw[0]
			var row: Array[MateBrain] = [make.call("kori", 400.0, 150.0, 20)]
			for k in range(1, 10):
				var mate: MateBrain = make.call("kori", 0.0, 150.0, 20 + k)
				mate.place(MateCrowd._spot_beside(mate, row[k - 1], 1), mate.floor_y)
				row.append(mate)
			var flier: MateBrain = make.call("kori", 0.0, 150.0, 2)
			flier.place(row[0].foot_x, row[0].floor_y - MateCrowd.BODY_HEIGHT * row[0].height - 0.05 * row[0].height)
			flier.drop(vxh * flier.height, 0.0)
			if throw[1]:  # (its second over heads used up already)
				flier.skim(Vector2(flier.foot_x, flier.foot_y), vxh * flier.height, MateCrowd.SKIM_TIME)
			var mates: Array[MateBrain] = row.duplicate()
			mates.append(flier)
			var on_heads := {"frames": 0}
			_crowd_run(mates, 4.0, func() -> void:
				# (Riding over a head: in the air, not falling, its feet on top of one.)
				if flier.state == MateBrain.State.FALL and flier.velocity().y == 0.0:
					for mate in row:
						if absf(flier.foot_y - (mate.floor_y - MateCrowd.BODY_HEIGHT * mate.height)) < 0.01 \
								and absf(flier.foot_x - mate.foot_x) < MateCrowd.half_width(flier) + MateCrowd.half_width(mate):
							on_heads["frames"] += 1
							break, fps)
			riding = maxf(riding, on_heads["frames"] / fps)
			# (Among them: on the floor between the first and the last, clear of every one of them once
			# the whole row has had four seconds more to make room.)
			_crowd_run(mates, 4.0, Callable(), fps)
			landed_at.append("%d (the row %d to %d)" % [roundi(flier.foot_x), roundi(row[0].foot_x), roundi(row[-1].foot_x)])
			var apart := flier.on_floor()
			for mate in row:
				apart = apart and MateCrowd.overlap(flier, mate) <= 0.0
			if not apart or flier.foot_x <= row[0].foot_x or flier.foot_x >= row[-1].foot_x:
				astray += 1
		_check(riding <= 1.05, "thrown along low over a long row of mates standing close together, with the only gap too far along to reach in time, it rides over their heads for no more than a second in all (%.2f s at worst, at %d frames a second)"
			% [riding, fps])
		_check(astray == 0, "and then comes down among them, further along than the first (never sent back behind it, also when its second over heads was used up already), and they make room for it (landed at %s; at %d frames a second)"
			% [", ".join(landed_at), fps])

		# A short row: four mates the usual gap apart with open floor beyond the last, thrown along at 3
		# heights a second, and at 2.5 (when it is over the last two heads at once); five, thrown along
		# at 3 (over the last two heads at once too: the longest it rides); and five, then a slot a
		# little wider than it, then one more standing on its own with open floor beyond, thrown along
		# at 5. Its second over their heads runs out while it is over the last head of the row (or the
		# one on its own), with room right beside: it goes on off that head into the room, rather than
		# stopping dead on it and dropping through its body.
		var sank := {"px": 0.0}
		var landings := []
		var inside := 0
		var rides := []
		var longest := 0.0
		for short_row: Array in [[4, 0.0, 3.0], [4, 0.0, 2.5], [5, 0.0, 3.0], [5, 1.05, 5.0]]:  # (how many, the slot after them in bodies (0: no one beyond), the throw)
			var row: Array[MateBrain] = [make.call("kori", 300.0, 150.0, 20)]
			for k in range(1, short_row[0]):
				var mate: MateBrain = make.call("kori", 0.0, 150.0, 20 + k)
				mate.place(MateCrowd._spot_beside(mate, row[k - 1], 1), mate.floor_y)
				row.append(mate)
			if short_row[1] > 0.0:
				var lone: MateBrain = make.call("kori", 0.0, 150.0, 40)
				lone.place(MateCrowd._spot_beside(lone, row[-1], 1) + short_row[1] * 2.0 * MateCrowd.half_width(lone), lone.floor_y)
				row.append(lone)
			var flier: MateBrain = make.call("kori", 0.0, 150.0, 2)
			flier.place(row[0].foot_x, row[0].floor_y - MateCrowd.BODY_HEIGHT * row[0].height - 0.05 * row[0].height)
			flier.drop(short_row[2] * flier.height, 0.0)
			var mates: Array[MateBrain] = row.duplicate()
			mates.append(flier)
			var landing := {"overlap": -INF, "landed": false, "riding": 0}
			_crowd_run(mates, 4.0, func() -> void:
				if flier.state == MateBrain.State.FALL:
					var on_top := false
					for mate in row:
						var top := mate.floor_y - MateCrowd.BODY_HEIGHT * mate.height
						if absf(flier.foot_x - mate.foot_x) < MateCrowd.half_width(flier) + MateCrowd.half_width(mate) - MateCrowd.TOUCH_SLACK:
							sank["px"] = maxf(sank["px"], flier.foot_y - top)
							# (Riding over a head: in the air, not falling, its feet on top of one.)
							on_top = on_top or (flier.velocity().y == 0.0 and absf(flier.foot_y - top) < 0.01)
					if on_top:
						landing["riding"] += 1
				elif not landing["landed"]:
					landing["landed"] = true
					for mate in row:
						landing["overlap"] = maxf(landing["overlap"], MateCrowd.overlap(flier, mate)), fps)
			landings.append("%d (the last at %d)" % [roundi(flier.foot_x), roundi(row[-1].foot_x)])
			if not landing["landed"] or landing["overlap"] > 0.0:
				inside += 1
			rides.append("%.2f" % (landing["riding"] / fps))
			longest = maxf(longest, landing["riding"] / fps)
		_check(sank["px"] <= MateCrowd.HEAD_SINK * 150.0 and inside == 0, "thrown along over a short row with room right beside the last head it is over when its second runs out, it goes on off that head into the room: its feet never sink into a head (%.1f px at most) and it lands clear of every mate (landed at %s; at %d frames a second)"
			% [sank["px"], ", ".join(landings), fps])
		# Once its second is up it only finishes the heads it is over (at most this one and the next),
		# at no less than the slide-off speed.
		var kori: MateBrain = make.call("kori", 0.0)
		var limit := MateCrowd.SKIM_TIME + 2.0 * 2.0 * MateCrowd.half_width(kori) / (MateCrowd.SLIDE_OFF * kori.height)
		_check(longest <= limit, "and it rides over their heads for no longer than its second and the time it takes to cross two heads at the slide-off speed (%.2f s; riding %s s; at %d frames a second)"
			% [limit, ", ".join(rides), fps])
		_check_late_on_heads(make, fps)


## A mate that has already ridden over heads for its second in this flight
## ([constant MateCrowd.SKIM_TIME]), coming down just above the head of a mate standing on its own
## with open floor on both sides, at [param fps] frames a second. Thrown gently along (at 0.6, 1 and
## 1.4 heights a second, more slowly than it would slide off) onto the near corner (its middle not
## yet over the head), it slides back off that corner and lands beside it, as it would with time to
## spare, rather than riding across the whole head and off the far side. Let go of there, with no
## speed of its own (a little before the middle, and a little past it), it slides off the side it is
## nearer, as it would with time to spare, rather than dropping through the head. Its feet never
## sink into the head. [param make] makes a mate as in _test_mate_collisions.
func _check_late_on_heads(make: Callable, fps: float) -> void:
	for let_go: bool in [false, true]:
		# (Each: its own speed in heights a second, and where it comes down, in the reach of the two
		# from the other's middle, below 0 before it.)
		var throws := [[0.0, -0.3], [0.0, 0.2]] if let_go else [[0.6, -0.8], [1.0, -0.8], [1.4, -0.8]]
		var seen := {"deep": 0.0, "riding": 0}
		var landed := []
		var bad := 0
		for throw: Array in throws:
			var lone: MateBrain = make.call("kori", 1000.0, 150.0, 40)
			var flier: MateBrain = make.call("kori", 0.0, 150.0, 2)
			_late_on_head(lone, flier, throw[0], throw[1], fps, seen)
			landed.append(roundi(flier.foot_x))
			# (It lands on the side it came down on.)
			if not flier.on_floor() or (flier.foot_x - lone.foot_x) * throw[1] <= 0.0 or MateCrowd.overlap(flier, lone) > 0.0:
				bad += 1
		_check(bad == 0 and seen["deep"] <= MateCrowd.HEAD_SINK * 150.0, "one that has used up its second over heads, %s and lands beside it, its feet never sinking into the head (%.1f px at most; riding %.2f s in all; landed at %s, the other at 1000; at %d frames a second)"
			% ["let go of just above another's head with no speed of its own, slides off the side it is nearer" if let_go
				else "thrown gently along onto the near corner of a mate standing on its own, slides back off that corner",
				seen["deep"], seen["riding"] / fps, landed, fps])


## Lets go of [param flier] just above [param other]'s head, [param at] of the two's reach from its
## middle (below 0: before it), going along at [param vxh] of its heights a second, as if it had
## ridden over heads for its second already ([constant MateCrowd.SKIM_TIME]), and runs the two on
## for four seconds at [param fps] frames a second. In [param seen], "deep" is the furthest (px)
## its feet went under the top of the head while it was over it, and "riding" the frames it rode on
## top of the head (both kept from earlier calls).
func _late_on_head(other: MateBrain, flier: MateBrain, vxh: float, at: float, fps: float, seen: Dictionary) -> void:
	var reach := MateCrowd.half_width(other) + MateCrowd.half_width(flier)
	var top := other.floor_y - MateCrowd.BODY_HEIGHT * other.height
	flier.place(other.foot_x + at * reach, top - 0.05 * other.height)
	flier.drop(vxh * flier.height, 0.0)
	flier.skim(Vector2(flier.foot_x, flier.foot_y), vxh * flier.height, MateCrowd.SKIM_TIME)  # (its second used up)
	_crowd_run([other, flier] as Array[MateBrain], 4.0, func() -> void:
		if flier.state == MateBrain.State.FALL and absf(flier.foot_x - other.foot_x) < reach - MateCrowd.TOUCH_SLACK:
			seen["deep"] = maxf(seen["deep"], flier.foot_y - top)
			if flier.velocity().y == 0.0 and absf(flier.foot_y - top) < 0.01:
				seen["riding"] += 1, fps)


## Throws [param flier] along at [param vxh] of its heights a second so that the top of the throw
## is [param d] px above [param other]'s head, [param before_middle] of the way back from its middle
## towards the edge the throw comes from (in the two mates' reach), 0.3 s after it is thrown.
func _throw_over(flier: MateBrain, other: MateBrain, vxh: float, d: float, before_middle: float) -> void:
	var top := other.floor_y - MateCrowd.BODY_HEIGHT * other.height
	var apex := Vector2(other.foot_x - before_middle * (MateCrowd.half_width(other) + MateCrowd.half_width(flier)), top - d)
	var fall := MateBrain.GRAVITY_ACCEL * flier.height
	var speed := vxh * flier.height
	flier.place(apex.x - 0.3 * speed, apex.y + 0.5 * fall * 0.3 * 0.3)
	flier.drop(speed, -0.3 * fall)


## A small mate let go of over a big one's head, or thrown gently along onto it (more slowly than it
## would slide off), at 60 and at 30 frames a second. Let go of with the hand still drifting a
## little, it comes down at (or close to) the spot beside the head, instead of being flung off.
## Thrown along, it goes across the head the way it was thrown and leaves it at its own speed, so
## the harder the throw, the further past the spot it lands, instead of being turned round or
## stopped dead beside the head. And one let go of with no sideways speed over the near half of a
## head, with a taller mate standing just beside that side, slides off the other side to the spot
## beside it, even though the tall one's side eases it out on the way. [param make] makes a mate as
## in _test_mate_collisions.
func _check_slow_throws_on_heads(make: Callable) -> void:
	for fps: float in [60.0, 30.0]:
		# Let go of with the hand drifting 6 px in the last 0.12 s.
		var worst := 0.0
		var down := true
		for pair: Array in [["pebble", 90.0], ["kori", 150.0]]:
			for off: float in [-0.2, 0.0, 0.2]:
				var big: MateBrain = make.call("ember", 1000.0, 260.0, 1)
				var small: MateBrain = make.call(pair[0], 0.0, pair[1], 2)
				var reach := MateCrowd.half_width(big) + MateCrowd.half_width(small)
				var at := Vector2(1000.0 + off * reach, big.floor_y - MateCrowd.BODY_HEIGHT * big.height - 0.05 * small.height)
				_let_go_drifting(small, [big, small] as Array[MateBrain], at, 6.0, fps)
				var nearest := minf(absf(small.foot_x - MateCrowd._spot_beside(small, big, 1)), absf(small.foot_x - MateCrowd._spot_beside(small, big, -1)))
				worst = maxf(worst, nearest / small.height)
				down = down and small.on_floor() and MateCrowd.overlap(small, big) <= 0.0
		_check(down and worst <= 0.5, "a mate let go of just above another's head, with the hand drifting 6 px as it lets go, lands within half its height of the spot beside it (%.2f of its height at most, at %d frames a second)"
			% [worst, fps])

		# Thrown along onto Ember's head, over its middle, at more and more speed.
		for pair: Array in [["pebble", 90.0], ["kori", 150.0]]:
			var past := []
			var growing := true
			for vxh: float in [0.0, 1.0, 2.0, 3.0]:
				var big: MateBrain = make.call("ember", 1000.0, 260.0, 1)
				var small: MateBrain = make.call(pair[0], 0.0, pair[1], 2)
				var at := Vector2(1000.0, big.floor_y - MateCrowd.BODY_HEIGHT * big.height - 0.05 * small.height)
				if vxh == 0.0:
					_let_go_drifting(small, [big, small] as Array[MateBrain], at, 6.0, fps)
				else:
					small.place(at.x, at.y)
					small.drop(vxh * small.height, 0.0)
					_crowd_run([big, small] as Array[MateBrain], 3.0, Callable(), fps)
				var beyond := small.foot_x - MateCrowd._spot_beside(small, big, 1)
				growing = growing and small.on_floor() and (past.is_empty() or beyond > past[-1] + 1.0)
				past.append(roundi(beyond))
			_check(growing, "%s thrown along onto a big mate's head at 1, 2 and 3 of its heights a second, more slowly than it slides off, lands further past the spot beside it the harder it is thrown (%s px past it, the first let go of with the hand drifting 6 px; at %d frames a second)"
				% [String(pair[0]).capitalize(), past, fps])

		# Let go of over the right half of Rowan's head, with Lark (taller) standing just beside it.
		var under: MateBrain = make.call("rowan", 900.0, 150.0, 1)
		var tall: MateBrain = make.call("lark", 0.0, 167.0, 3)
		var flier: MateBrain = make.call("kori", 0.0, 150.0, 2)
		tall.place(MateCrowd._spot_beside(tall, under, 1), tall.floor_y)
		flier.place(900.0 + 0.3 * (MateCrowd.half_width(under) + MateCrowd.half_width(flier)), under.floor_y - MateCrowd.BODY_HEIGHT * under.height - 0.05 * flier.height)
		flier.drop()
		_crowd_run([under, tall, flier] as Array[MateBrain], 3.0, Callable(), fps)
		var spot := MateCrowd._spot_beside(flier, under, -1)
		_check(flier.on_floor() and absf(flier.foot_x - spot) < 1.0,
			"one let go of over a head, with a taller mate just beside it on the side it is nearer, slides off the other side to the spot beside it, though the tall one eases it out on the way (landed at %d; the spot is at %d; at %d frames a second)"
			% [roundi(flier.foot_x), roundi(spot), fps])


## Mates that bounce back towards a slot only just wide enough for them drop into it:
## [br]- One dropped with a little push (2 heights a second, either way) from 0.7 of a height above
##   another's head, a little off its middle, between slots 0 to 8 px wider than it: it bounces
##   off the head at the least speed, which the head gives it, so coming down on the head again it
##   slides off into a slot as one let go of there does, rather than carrying that speed on across
##   the head as if thrown. It is down within 1.4 s, clear of all three (at 60 frames a second,
##   where carrying it on takes longer than that).
## [br]- One thrown along at 4 and 6 heights a second just above a head, towards a slot 3 px wider
##   than it with a taller mate beyond: it skims over the head, runs into the tall one's side and
##   bounces back slowly, and caught only by the corner of the head it skimmed over, it drops back
##   into the slot rather than sliding back across that head. In the slot within 1.2 s, at 60 and at
##   30 frames a second.
## [br][param make] makes a mate as in _test_mate_collisions.
func _check_bounces_into_slots(make: Callable) -> void:
	var fps := 60.0
	var seen := {"runs": 0, "bad": 0, "air": 0.0}
	for extra: float in [0.0, 2.0, 5.0, 8.0]:
		for vxh: float in [-2.0, 2.0]:
			for off: float in [-0.3, 0.3]:
				var under: MateBrain = make.call("rowan", 900.0, 150.0, 1)
				var flier: MateBrain = make.call("kori", 0.0, 150.0, 2)
				var left: MateBrain = make.call("sherlock", 0.0, 150.0, 3)
				var right: MateBrain = make.call("lark", 0.0, 167.0, 4)
				var slot := 2.0 * MateCrowd.half_width(flier) + extra
				left.place(900.0 - MateCrowd.half_width(under) - slot - MateCrowd.half_width(left), left.floor_y)
				right.place(900.0 + MateCrowd.half_width(under) + slot + MateCrowd.half_width(right), right.floor_y)
				var reach := MateCrowd.half_width(under) + MateCrowd.half_width(flier)
				flier.place(900.0 + off * reach, under.floor_y - MateCrowd.BODY_HEIGHT * under.height - 0.7 * under.height)
				flier.drop(vxh * flier.height, 0.0)
				var air := {"frames": 0}
				_crowd_run([left, under, right, flier] as Array[MateBrain], 3.0, func() -> void:
					if flier.state == MateBrain.State.FALL:
						air["frames"] += 1, fps)
				var apart := flier.on_floor()
				for mate: MateBrain in [left, under, right]:
					apart = apart and MateCrowd.overlap(flier, mate) <= 0.0
				seen["runs"] += 1
				seen["air"] = maxf(seen["air"], air["frames"] / fps)
				if not apart or air["frames"] > 1.4 * fps:
					seen["bad"] += 1
	_check(seen["bad"] == 0, "one dropped with a little push from above a mate between two slots only just wide enough for it bounces off and slides into a slot within 1.4 s, clear of all three (%.2f s at worst; %d of %d runs not)"
		% [seen["air"], seen["bad"], seen["runs"]])

	for rate: float in [60.0, 30.0]:
		var worst := 0.0
		var landed := []
		var bad := 0
		var slot_at := Vector2.ZERO
		for vxh: float in [4.0, 6.0]:
			for off: float in [-0.3, 0.0, 0.3]:
				var under: MateBrain = make.call("rowan", 900.0, 150.0, 1)
				var flier: MateBrain = make.call("kori", 0.0, 150.0, 2)
				var tall: MateBrain = make.call("lark", 0.0, 167.0, 3)
				var slot_from := 900.0 + MateCrowd.half_width(under)
				var slot_to := slot_from + 2.0 * MateCrowd.half_width(flier) + 3.0
				slot_at = Vector2(slot_from, slot_to)
				tall.place(slot_to + MateCrowd.half_width(tall), tall.floor_y)
				var reach := MateCrowd.half_width(under) + MateCrowd.half_width(flier)
				flier.place(900.0 + off * reach, under.floor_y - MateCrowd.BODY_HEIGHT * under.height - 0.05 * under.height)
				flier.drop(vxh * flier.height, 0.0)
				var air := {"frames": 0}
				_crowd_run([under, tall, flier] as Array[MateBrain], 3.0, func() -> void:
					if flier.state == MateBrain.State.FALL:
						air["frames"] += 1, rate)
				worst = maxf(worst, air["frames"] / rate)
				landed.append(roundi(flier.foot_x))
				# (In the slot: between the two, touching neither once they have been eased apart.)
				var in_slot := under.foot_x < flier.foot_x and flier.foot_x < tall.foot_x \
						and MateCrowd.overlap(flier, under) <= 0.0 and MateCrowd.overlap(flier, tall) <= 0.0
				if not flier.on_floor() or not in_slot or air["frames"] > 1.2 * rate:
					bad += 1
		_check(bad == 0, "one thrown along just above a head towards a slot only just wide enough for it, with a taller mate beyond, bounces back off the tall one and drops into the slot within 1.2 s (%.2f s at worst; landed at %s, the slot %d to %d; at %d frames a second)"
			% [worst, landed, roundi(slot_at.x), roundi(slot_at.y), rate])


## A mate thrown gently along onto the head of one walking the same way more quickly (Ember, at
## 0.55 of its heights a second), or let go of there with the hand drifting 10 or 20 px as Ember
## sets off, at 60 and at 30 frames a second. It goes across the head and off its front edge,
## falling on from there, so the walker, catching it up, meets its side and turns round or stops:
## it is down ahead of the walker within 1.5 s, and the walker is no longer walking into it when it
## lands (walking its way while touching it). (It is not kept at head height beside the walker,
## carried along by it, until its own speed has gone.) [param make] makes a mate as in
## _test_mate_collisions.
func _check_throws_onto_walkers(make: Callable) -> void:
	for fps: float in [60.0, 30.0]:
		var worst := 0.0
		var bad := 0
		var runs := 0
		# (Who rides, how tall, thrown at how many of its heights a second (below 0: let go of with the
		# hand drifting that many px), and where, in the two mates' reach from Ember's middle.)
		for ride: Array in [["lark", 167.0, 0.8, 0.3], ["pebble", 90.0, 1.2, 0.3], ["pebble", 90.0, -10.0, 0.3],
				["pebble", 90.0, -20.0, 0.3], ["kori", 150.0, -10.0, 0.0]]:
			var walker: MateBrain = make.call("ember", 600.0, 260.0, 1)
			var rider: MateBrain = make.call(ride[0], 0.0, ride[1], 2)
			var reach := MateCrowd.half_width(walker) + MateCrowd.half_width(rider)
			var at := Vector2(600.0 + ride[3] * reach, walker.floor_y - MateCrowd.BODY_HEIGHT * walker.height - 0.05 * walker.height)
			var mates: Array[MateBrain] = [walker, rider]
			var seen := {"air": 0, "walking_into": false}
			var watch := func() -> void:
				if rider.state == MateBrain.State.FALL:
					seen["air"] += 1
					seen["walking_into"] = walker.walking_direction() == 1 and MateCrowd.overlap(walker, rider) > -1.0
			if ride[2] < 0.0:
				_let_go_drifting(rider, mates, at, -ride[2], fps, func() -> void: walker.walk_to(1500.0), watch)
			else:
				walker.walk_to(1500.0)
				rider.place(at.x, at.y)
				rider.drop(ride[2] * rider.height, 0.0)
				_crowd_run(mates, 3.0, watch, fps)
			runs += 1
			worst = maxf(worst, seen["air"] / fps)
			if not rider.on_floor() or seen["air"] > 1.5 * fps or seen["walking_into"] or rider.foot_x <= walker.foot_x \
					or MateCrowd.overlap(walker, rider) > 0.0:
				bad += 1
		_check(bad == 0, "a mate thrown gently along onto the head of one walking the same way more quickly (or let go of there with the hand drifting 10 or 20 px) is down ahead of it within 1.5 s, and the walker is no longer walking into it (%.2f s at worst; %d of %d runs not; at %d frames a second)"
			% [worst, bad, runs, fps])


## Every buddy that ships, as it is drawn now (its own shape and height, unlike the checks above,
## which fix them): each thrown over Kori (the top of the throw a height of its own above Kori's
## head) and Kori over it in the same way, each let go of just above Kori's head and Kori just
## above its head, and each walking into Kori and Kori into it. Whatever shape and size a buddy is
## drawn with: the one thrown lands on the far side, the one let go of comes down beside without
## sinking into the head, and the walker never walks through; each is on the floor within three
## seconds, never held level in mid-air for more than 1.5 s at a time, and the two are apart once
## they have come to rest.
## [br]The buddies come from [param library], _test_mate_collisions' own (so none is loaded twice):
## those whose shapes it has fixed ([param shapes]) are given back the shapes they are drawn with
## ([param drawn], taken as each was first loaded) for this check, and fixed again afterwards.
## [param clock], [param conductor] and [param settings] as in _test_mate_collisions.
func _check_every_buddy_bumps(library: CharacterLibrary, drawn: Dictionary, shapes: Dictionary, clock: BeatClock,
		conductor: Conductor, settings: AppSettings) -> void:
	for id: String in drawn:
		library.load_character(id).aspect_ratio = drawn[id]
	var make := func(id: String, seed_value: int) -> MateBrain:
		var character := library.load_character(id)
		return _crowd_brain(character, clock, conductor, settings, 900.0, clampf(character.preferred_height, 60.0, 400.0), seed_value)
	var ids := []
	var bad := []
	for info: CharacterLibrary.CharacterInfo in library.available():
		if not info.is_bundled():
			continue
		ids.append(info.id)
		for kind: String in ["thrown over", "let go of over", "walking into"]:
			for kori_moves: bool in [false, true]:
				var moving_id := "kori" if kori_moves else info.id
				var still_id := info.id if kori_moves else "kori"
				var problem := _bump_into(make.call(moving_id, 1), make.call(still_id, 2), kind)
				if problem != "":
					bad.append("%s %s %s: %s" % [moving_id, kind, still_id, problem])
	_check(ids.size() >= 8 and bad.is_empty(), "every buddy as it is drawn now (%s), thrown over Kori, let go of over its head or walking into it, and Kori into each of them: lands beyond, comes down beside without sinking in, or stops, is on the floor within 3 s, never held in mid-air, and the two end up apart%s"
		% [", ".join(ids), "" if bad.is_empty() else " (not: %s)" % "; ".join(bad)])
	for id: String in shapes:
		if drawn.has(id):
			library.load_character(id).aspect_ratio = shapes[id]


## [param moving] is thrown over [param still] (standing at x = 900), let go of just above
## its head, or walks into it, as [param kind] says ("thrown over", "let go of over" or "walking
## into"), from where it is put here, and the two are run on for seven seconds. Returns what went
## wrong ("" if nothing; see _check_every_buddy_bumps).
func _bump_into(moving: MateBrain, still: MateBrain, kind: String) -> String:
	var reach := MateCrowd.half_width(moving) + MateCrowd.half_width(still)
	var top := still.floor_y - MateCrowd.BODY_HEIGHT * still.height
	match kind:
		"thrown over":
			# (Aimed so that the top of the throw, 0.3 s after it, is a height of its own above the
			# other's head, over its middle: as high a throw over it whatever the two look like.)
			var gravity := MateBrain.GRAVITY_ACCEL * moving.height
			var from_x := 900.0 - reach - 0.5 * moving.height
			moving.place(from_x, top - moving.height + 0.5 * gravity * 0.3 * 0.3)
			moving.drop((900.0 - from_x) / 0.3, -0.3 * gravity)
		"let go of over":
			moving.place(900.0 + 0.3 * reach, top - 0.05 * still.height)
			moving.drop()
		_:
			moving.place(900.0 - reach - 2.0 * moving.height, moving.floor_y)
			moving.walk_to(1500.0)
	var seen := {"air": 0.0, "level": 0.0, "longest": 0.0, "was_y": moving.foot_y, "passed": false, "worst": -INF, "deep": 0.0}
	var mates: Array[MateBrain] = [still, moving]
	_crowd_run(mates, 7.0, func() -> void:
		if moving.state == MateBrain.State.FALL:
			seen["air"] += 1.0 / 60.0
			seen["level"] = seen["level"] + 1.0 / 60.0 if absf(moving.foot_y - seen["was_y"]) < 0.01 else 0.0
			seen["longest"] = maxf(seen["longest"], seen["level"])
			if absf(moving.foot_x - still.foot_x) < reach - MateCrowd.TOUCH_SLACK:
				seen["deep"] = maxf(seen["deep"], moving.foot_y - top)
		seen["was_y"] = moving.foot_y
		seen["passed"] = seen["passed"] or moving.foot_x > still.foot_x
		if moving.on_floor():
			seen["worst"] = maxf(seen["worst"], MateCrowd.overlap(moving, still)))
	var problems := []
	if not (moving.on_floor() and still.on_floor()) or seen["air"] > 3.0:
		problems.append("in the air %.2f s" % seen["air"])
	if seen["longest"] > 1.5:
		problems.append("held level in mid-air %.2f s" % seen["longest"])
	if seen["deep"] > 0.15 * still.height:
		problems.append("sank %.0f px into its head" % seen["deep"])
	if MateCrowd.overlap(moving, still) > 0.0:
		problems.append("overlapping %.0f px at rest" % MateCrowd.overlap(moving, still))
	if kind == "thrown over" and moving.foot_x <= still.foot_x:
		problems.append("landed short, at %d (the other at %d)" % [roundi(moving.foot_x), roundi(still.foot_x)])
	if kind == "walking into" and (seen["passed"] or seen["worst"] > 0.05 * minf(moving.height, still.height)):
		problems.append("walked %s (overlapping %.0f px)" % ["through" if seen["passed"] else "into it", seen["worst"]])
	return ", ".join(problems)


## Carries [param flier] down to [param at] from 300 px above it over a second, as the mouse
## would, holds it there, and lets go of it with the hand drifting [param drift] px to the right
## over the last 0.12 s; then calls [param on_release] (if given) and runs [param mates] (the flier
## among them) on for three seconds, at [param fps] frames a second, bumping them into each other
## as the app does and calling [param watch] (if given) after each frame.
func _let_go_drifting(flier: MateBrain, mates: Array[MateBrain], at: Vector2, drift: float, fps: float,
		on_release: Callable = Callable(), watch: Callable = Callable()) -> void:
	var step := 1.0 / fps
	var held := 1.5
	flier.place(at.x - drift, at.y - 300.0)
	flier.begin_drag()
	for i in range(roundi(held * fps)):
		var t := (i + 1) * step
		var x := at.x - drift + drift * clampf((t - (held - 0.12)) / 0.12, 0.0, 1.0)
		flier.drag_to(x, lerpf(at.y - 300.0, at.y, minf(t, 1.0)))
		for mate in mates:
			mate.update(step)
		MateCrowd.step(mates, step)
	flier.end_drag()
	if on_release.is_valid():
		on_release.call()
	_crowd_run(mates, 3.0, watch, fps)


## Carries the first of [param mates] along the floor to [param to_x] at [param pace] of its
## heights a second, as the mouse would, bumping them all into each other, and lets go. Returns
## how often one of the others was moved back the way it had just been moved ("back"), the worst
## overlap between the second and third ("worst"), and whether the second went past the third's
## middle ("passed").
func _carry_through(mates: Array[MateBrain], to_x: float, pace: float) -> Dictionary:
	var held := mates[0]
	var from_x := held.foot_x
	var frames := roundi(absf(to_x - from_x) / (pace * held.height) * 60.0)
	var seen := {"back": 0, "worst": -INF, "passed": false}
	var last_x := []
	var last_move := []
	for mate in mates:
		last_x.append(mate.foot_x)
		last_move.append(0.0)
	var in_order := mates.size() < 3 or mates[1].foot_x < mates[2].foot_x
	held.begin_drag()
	for i in range(frames + 30):
		held.drag_to(lerpf(from_x, to_x, minf(float(i) / frames, 1.0)), held.floor_y - 0.05 * held.height)
		for mate in mates:
			mate.update(1.0 / 60.0)
		MateCrowd.step(mates, 1.0 / 60.0)
		for k in range(1, mates.size()):
			var moved: float = mates[k].foot_x - last_x[k]
			if moved * last_move[k] < 0.0 and absf(moved) > 0.2:
				seen["back"] += 1
			if absf(moved) > 0.01:
				last_move[k] = moved
			last_x[k] = mates[k].foot_x
		if mates.size() >= 3:
			seen["worst"] = maxf(seen["worst"], MateCrowd.overlap(mates[1], mates[2]))
			if (mates[1].foot_x < mates[2].foot_x) != in_order:
				seen["passed"] = true
	held.end_drag()
	return seen


## A mate called [param character], [param h] pixels tall, standing at [param x] on a 1920 by 1080
## screen, for the checks above. Its random choices are always the same (for the same
## [param seed_value]).
func _crowd_brain(character: CharacterBase, clock: BeatClock, conductor: Conductor, settings: AppSettings,
		x: float, h: float, seed_value: int = 11) -> MateBrain:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var brain := MateBrain.new(clock, conductor, settings, character, rng)
	brain.height = h
	brain.left_x = 0.0
	brain.right_x = 1920.0
	brain.top_y = 0.0
	brain.floor_y = 1040.0
	brain.place(x, brain.floor_y)
	return brain


## Moves [param brains] on by [param seconds] at [param fps] frames a second, bumping them into
## each other after every frame as the app does, and calls [param watch] after each. Returns the
## furthest the bumping moved a mate on the floor in one frame, in pixels.
func _crowd_run(brains: Array[MateBrain], seconds: float, watch: Callable = Callable(), fps: float = 60.0) -> float:
	var furthest := 0.0
	var before := PackedFloat64Array()
	before.resize(brains.size())
	for i in range(roundi(seconds * fps)):
		for k in range(brains.size()):
			if brains[k] != null:
				brains[k].update(1.0 / fps)
				before[k] = brains[k].foot_x
		MateCrowd.step(brains, 1.0 / fps)
		for k in range(brains.size()):
			if brains[k] != null and brains[k].on_floor():
				furthest = maxf(furthest, absf(brains[k].foot_x - before[k]))
		if watch.is_valid():
			watch.call()
	return furthest


## As [method _crowd_run], for [param seconds], but with frames as long as [param frames] says
## (in seconds), taken in turn over and over, as when the computer is busy.
func _crowd_run_frames(brains: Array[MateBrain], seconds: float, frames: Array) -> void:
	var gone := 0.0
	var k := 0
	while gone < seconds:
		var dt: float = frames[k % frames.size()]
		k += 1
		for brain in brains:
			if brain != null:
				brain.update(dt)
		MateCrowd.step(brains, dt)
		gone += dt


## The mates' own windows on the desktop while the app bumps them into each other
## (BuddyDesktopApp.bump_mates): a window keeps up with its mate in the same frame, so a mate
## knocked hard is never drawn outside it; and with nothing to bump, next to no time goes on it.
func _test_bumped_windows() -> void:
	print("Mates bumping into each other: their windows")
	var app := BuddyDesktopApp.new()
	app.library.scan()
	app.conductor = Conductor.new(app.clock)
	app.settings.persist = false
	app.settings.wander = false
	app.settings.auto_dance = false
	app.achievements = Achievements.new()  # (an empty list, kept nowhere)
	app.achievements.persist = false
	var windows: Array[Window] = []
	for id in ["kori", "ember", "pebble", "lark"]:
		var stage := MateStage.new()
		var window := Window.new()
		windows.append(window)
		stage.setup(app, window, MateSettings.new(id))
		# (A 1920 by 1080 screen, as the stage would tell the brain.)
		stage.brain.left_x = 0.0
		stage.brain.right_x = 1920.0
		stage.brain.top_y = 0.0
		stage.brain.floor_y = 1040.0
		app.stages.append(stage)
	var one := app.stages[0]
	var two := app.stages[1]
	var h := one.brain.height
	# One frame of the app at [param dt]: every stage moves its mate and places its window (as in
	# MateStage._process), then the bump. Returns how far the bump moved the first mate.
	var frame := func(dt: float) -> float:
		for stage in app.stages:
			if not stage.paused:
				stage.brain.update(dt)
				stage._apply_position()
				stage._redraw_if_changed()
		var placed := one.brain.foot_x
		app._bumped_frame = -1  # (every call here is a frame of its own)
		app.bump_mates(dt)
		return absf(one.brain.foot_x - placed)
	# How far a mate's feet are from the middle of its window, sideways, in pixels.
	var off_centre := func(stage: MateStage) -> float:
		return absf(stage.brain.foot_x - stage.window.position.x - stage.window.size.x / 2.0)

	# Thrown as hard as can be at another, at 30 frames a second.
	two.brain.place(1000.0, 1040.0)
	app.stages[2].brain.place(1600.0, 1040.0)
	app.stages[3].brain.place(150.0, 1040.0)
	one.brain.place(450.0, 1040.0 - 0.5 * h)
	one.brain.drop(26.0 * h, 0.0)
	var seen := {"put_back": 0.0, "off": 0.0, "origin": true}
	for i in range(60):
		seen["put_back"] = maxf(seen["put_back"], frame.call(1.0 / 30.0))
		for stage in app.stages:
			seen["off"] = maxf(seen["off"], off_centre.call(stage))
			if stage.view.origin != Vector2(stage.window.position):
				seen["origin"] = false
	_check(seen["put_back"] > 0.2 * h, "a hard throw at 30 frames a second is put back by the bump after its window was placed (%.0f px)" % seen["put_back"])
	_check(seen["off"] <= 1.0 and seen["origin"],
		"and each window follows its mate in the same frame: the feet stay in the middle of the window (%.1f px out at most)" % seen["off"])

	# A mate hidden for a full-screen game is left alone, and inside a room nothing about the
	# window is moved.
	two.paused = true
	var hidden_at := two.window.position
	var spot := one.brain.foot_x
	two.brain.place(spot, 1040.0)
	frame.call(1.0 / 60.0)
	_check(two.window.position == hidden_at and two.brain.foot_x == spot, "a paused mate is not bumped, and its window stays where it is")
	two.paused = false
	two.inside = true
	two.brain.place(two.brain.foot_x + 200.0, 1040.0)
	two.follow_brain()
	_check(two.window.position == hidden_at, "inside a room a mate's window is never moved after it")
	two.inside = false

	# With nothing to bump, the app hardly notices.
	for k in range(app.stages.size()):
		app.stages[k].brain.place(200.0 + 480.0 * k, 1040.0)
	for i in range(30):
		frame.call(1.0 / 60.0)
	var where: Array[Vector2i] = []
	for stage in app.stages:
		where.append(stage.window.position)
	var started := Time.get_ticks_usec()
	for i in range(1000):
		app._bumped_frame = -1
		app.bump_mates(1.0 / 60.0)
	var each_frame := (Time.get_ticks_usec() - started) / 1000.0
	var still := true
	for k in range(app.stages.size()):
		if app.stages[k].window.position != where[k]:
			still = false
	_check(each_frame < 200.0 and still, "four mates standing apart take %.1f microseconds a frame to bump, and no window is moved" % each_frame)
	for stage in app.stages:
		stage.free()
	for window in windows:
		window.free()
	app.library.close_all()  # (its buddies' background work is called off and waited for)
	app.free()


## Dancing next to other mates, with the music keeping time with the frames: when a dance ends,
## the mate stays where its last pose left it (no one-frame step on by the sway of that pose and
## straight back); a mate dancing on its own takes its travelling moves the way there is room, and
## one hemmed in by the others picks only moves that stay on the spot.
func _test_dancing_mates() -> void:
	print("Mates bumping into each other: dancing")
	var library := CharacterLibrary.new()
	library.scan()
	var clock := BeatClock.new()
	var now := [0.0]  # (the music keeps time with the frames, not with the real clock)
	clock.time_source = func() -> float: return now[0]
	var conductor := Conductor.new(clock)
	conductor._rng.seed = 1  # (the same moves every time)
	var settings := AppSettings.new()
	settings.persist = false
	settings.wander = false
	settings.auto_dance = false
	var kori := library.load_character("kori")
	var brain := _crowd_brain(kori, clock, conductor, settings, 900.0, 150.0)
	var step := 1.0 / 60.0
	conductor.set_party(true)
	# Dance until the pose has swayed well to one side (well within ten seconds).
	var swayed := 0.0
	for i in range(600):
		now[0] += step
		brain.update(step)
		swayed = absf(brain.body.x) * brain.height
		if brain.in_party() and swayed > 10.0:
			break
	conductor.set_party(false)
	var stood := brain.foot_x
	var moved := 0.0
	for i in range(30):
		now[0] += step
		brain.update(step)
		moved = maxf(moved, absf(brain.foot_x - stood))
	_check(swayed > 10.0 and brain.state == MateBrain.State.IDLE and moved < 0.001,
		"a mate swayed %.1f px to the side when the party ends stays just there (it moves %.2f px)" % [swayed, moved])

	# Each travelling move, danced on its own with another mate standing close by on the side with
	# more screen: it travels the other way, and never shoves the other along.
	var ember := library.load_character("ember")
	var tick := func() -> void: now[0] += step
	for id in ["strut", "moonwalk", "cartwheel"]:
		var dancer := _crowd_brain(kori, clock, conductor, settings, 700.0, 150.0)
		var other := _crowd_brain(ember, clock, conductor, settings, 0.0, 150.0)
		var other_at := 700.0 + MateCrowd.half_width(dancer) + MateCrowd.half_width(other) + 10.0
		other.place(other_at, other.floor_y)
		MateCrowd.step([dancer, other] as Array[MateBrain], step)
		dancer.start_dance([Moves.find(id)] as Array[DanceMove])
		var went := {"right": dancer.foot_x, "left": dancer.foot_x}
		_crowd_run([dancer, other] as Array[MateBrain], 12.0, func() -> void:
			tick.call()
			went["right"] = maxf(went["right"], dancer.foot_x)
			went["left"] = minf(went["left"], dancer.foot_x))
		_check(other.foot_x == other_at and went["right"] <= 700.0 + 0.01 and went["left"] < 700.0 - 0.5 * dancer.height and not dancer.is_dancing(),
			"dancing \"%s\" on its own next to another mate, it travels away from it (%.0f px) and never pushes it" % [id, 700.0 - went["left"]])

	# Hemmed in by two mates (asleep, close by on both sides), a mate dancing by itself for four
	# minutes picks only moves that stay on the spot, and pushes neither.
	settings.auto_dance = true
	var hemmed := _crowd_brain(kori, clock, conductor, settings, 900.0, 150.0, 5)
	var left_one := _crowd_brain(ember, clock, conductor, settings, 0.0, 150.0, 6)
	var right_one := _crowd_brain(library.load_character("pebble"), clock, conductor, settings, 0.0, 150.0, 7)
	var left_at := 900.0 - MateCrowd.half_width(hemmed) - MateCrowd.half_width(left_one) - 0.3 * 150.0
	var right_at := 900.0 + MateCrowd.half_width(hemmed) + MateCrowd.half_width(right_one) + 0.3 * 150.0
	left_one.place(left_at, left_one.floor_y)
	right_one.place(right_at, right_one.floor_y)
	left_one.sleep(600.0)
	right_one.sleep(600.0)
	var danced := {"moves": 0, "travelling": 0, "was": "", "pushed": 0.0}
	_crowd_run([hemmed, left_one, right_one] as Array[MateBrain], 240.0, func() -> void:
		tick.call()
		var name := hemmed.current_move_name()
		if name != "" and name != danced["was"]:
			danced["moves"] += 1
			if hemmed._session.current.travels:
				danced["travelling"] += 1
		danced["was"] = name
		danced["pushed"] = maxf(danced["pushed"], maxf(absf(left_one.foot_x - left_at), absf(right_one.foot_x - right_at))))
	_check(danced["moves"] >= 5 and danced["travelling"] == 0 and danced["pushed"] < 0.5 * hemmed.height,
		"hemmed in by others, a mate dancing by itself picks only moves that stay on the spot (%d moves, %d travelling), so it only nudges them as it sways (%.0f px at most)" % [danced["moves"], danced["travelling"], danced["pushed"]])
	settings.auto_dance = false
	library.close_all()


# ---- Hide and seek -----------------------------------------------------------------------------

## Runs [param game] and its brains for at most [param seconds] at 60 frames a second, until
## [param until] (given the game) is true. Returns true if it came true.
func _play(game: HideAndSeek, brains: Array, seconds: float, now: Array, until: Callable) -> bool:
	for _i in range(roundi(seconds * 60.0)):
		now[0] += 1.0 / 60.0
		for brain: MateBrain in brains:
			brain.update(1.0 / 60.0)
		game.update(1.0 / 60.0)
		if until.call(game):
			return true
	return false


func _test_hide_and_seek() -> void:
	print("Hide and seek: against the player")
	var clock := BeatClock.new()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var conductor := Conductor.new(clock)
	var settings := _quiet_settings()
	var library := CharacterLibrary.new()
	library.workshop = []
	library.scan()
	_check(HideAndSeek.switched_on(HideAndSeek.Mode.PLAYER) and HideAndSeek.switched_on(HideAndSeek.Mode.MATES),
		"both games are switched on")

	# The bush pictures: there, see-through round the bush, and as wide as the game thinks.
	var art_problems := PackedStringArray()
	for look in range(HideAndSeek.LOOKS):
		var texture := BushArt.texture(look)
		if texture == null:
			art_problems.append("bush_%d.webp cannot be read" % (look + 1))
			continue
		var image := texture.get_image()
		var aspect := float(image.get_width()) / image.get_height()
		if absf(aspect - HideAndSeek.LOOK_ASPECT[look]) > 0.02:
			art_problems.append("bush_%d is %.3f wide for its height, not %.3f" % [look + 1, aspect, HideAndSeek.LOOK_ASPECT[look]])
		if image.get_pixel(0, 0).a > 0.05 or image.get_pixel(image.get_width() - 1, 0).a > 0.05 \
				or image.get_pixel(int(image.get_width() * 0.5), int(image.get_height() * 0.7)).a < 0.95:
			art_problems.append("bush_%d is not cut out" % (look + 1))
	_check(art_problems.is_empty(), "the %d bush pictures are cut out, and as wide as the game draws them: %s" % [HideAndSeek.LOOKS, art_problems])

	# Every buddy that ships can play: its bushes are wide enough to hide it, stand on the floor
	# within its reach, and it hides behind one, sneaks about, and is found.
	var ids := PackedStringArray()
	var problems := PackedStringArray()
	for info in library.available():
		ids.append(info.id)
		var character := library.load_character(info.id)
		var brain := _standing_brain(character, settings, clock, conductor, 300.0, 11)
		brain.right_x = 1920.0
		var game := HideAndSeek.new(HideAndSeek.Mode.PLAYER, brain)
		var count := game.bushes.size()
		if count < HideAndSeek.FEWEST or count > HideAndSeek.MOST:
			problems.append("%s: %d bushes" % [info.id, count])
			continue
		for bush in game.bushes:
			if bush.width < MateCrowd.half_width(brain) * 2.0 or bush.x < brain.min_x() - 0.5 or bush.x > brain.max_x() + 0.5:
				problems.append("%s: a bush %.0f wide at %.0f" % [info.id, bush.width, bush.x])
		if not brain.playing:
			problems.append("%s: not playing" % info.id)
		var hid := _play(game, [brain], 30.0, now, func(g: HideAndSeek) -> bool: return g.phase == HideAndSeek.Phase.SEEKING)
		if not hid or not brain.hidden or game.hidden_in < 0 or absf(brain.foot_x - game.bushes[game.hidden_in].x) > 1.0:
			problems.append("%s: did not hide (phase %d)" % [info.id, game.phase])
			continue
		var wrong := (game.hidden_in + 1) % count
		if game.click_bush(wrong) or not brain.hidden or game.tries != 1 or game.prompt_key != "seek.not_here":
			problems.append("%s: a wrong bush found it" % info.id)
		var bush := game.bushes[game.hidden_in]
		if not game.click_bush(game.hidden_in) or brain.hidden or game.phase != HideAndSeek.Phase.FOUND:
			problems.append("%s: the right bush did not find it" % info.id)
		elif absf(brain.foot_x - bush.x) < HideAndSeek.clear_of(brain, bush) - 1.0 \
				and brain.foot_x > brain.min_x() + 1.0 and brain.foot_x < brain.max_x() - 1.0:
			problems.append("%s: came out still behind its bush" % info.id)
		game.stop()
		if brain.playing or brain.hidden or game.running():
			problems.append("%s: still playing after stop()" % info.id)
	_check(ids.size() >= 16 and problems.is_empty(),
		"every buddy that ships (%d) hides behind a bush, sneaks, and is found: %s" % [ids.size(), problems])

	# One game, step by step.
	var kori := library.load_character("kori")
	var hider := _standing_brain(kori, settings, clock, conductor, 800.0, 5)
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var game := HideAndSeek.new(HideAndSeek.Mode.PLAYER, hider, null, rng)
	var happened: Array = []
	game.happened.connect(func(what: String, tries: int) -> void: happened.append([what, tries]))
	_check(game.phase == HideAndSeek.Phase.HIDING and hider.state == MateBrain.State.WALK and hider.walk_speed > 1.0
		and game.prompt_key == "seek.hiding", "it runs off to a bush, in a hurry, and the prompt says so")
	var lefts: Array[float] = []
	for bush in game.bushes:
		lefts.append(bush.x)
	var in_order := true
	for i in range(1, lefts.size()):
		in_order = in_order and lefts[i] - lefts[i - 1] >= (game.bushes[i].width + game.bushes[i - 1].width) / 2.0
	_check(in_order, "the bushes stand left to right without overlapping")
	var looks := {}
	var neighbours_differ := true
	for i in range(game.bushes.size()):
		looks[game.bushes[i].look] = true
		if i > 0 and game.bushes[i].look == game.bushes[i - 1].look:
			neighbours_differ = false
	_check(neighbours_differ, "no two bushes side by side look the same")

	# Behind the bush: hidden, not bumped into, and nobody comes over to it.
	var other := _standing_brain(kori, settings, clock, conductor, 200.0, 6)
	_check(not hider.open_to(other), "a mate in a game is not open to a visit")
	_play(game, [hider], 20.0, now, func(g: HideAndSeek) -> bool: return g.phase == HideAndSeek.Phase.SNEAKING)
	_check(hider.hidden and not hider.bumps_into_others() and game.prompt_key == "seek.watch",
		"once behind a bush it is hidden, and nothing bumps into it")
	_check(not hider.pet() and not hider.feed() and hider.hidden and hider.particles.items.filter(
		func(p: Particle) -> bool: return p.kind == Particle.Kind.HEART).is_empty(),
		"behind its bush it cannot be petted or fed: no hearts give it away")
	# Sneaking: every bush rustles at once, and it may change bush, but only to the next one.
	var spots := {}
	var all_rustled := false
	var jumps_ok := true
	var last := game.hidden_in
	while game.phase == HideAndSeek.Phase.SNEAKING:
		now[0] += 1.0 / 60.0
		hider.update(1.0 / 60.0)
		game.update(1.0 / 60.0)
		var rustling := 0
		for bush in game.bushes:
			if bush.rustle > 0.0:
				rustling += 1
		all_rustled = all_rustled or rustling == game.bushes.size()
		if game.hidden_in != last:
			jumps_ok = jumps_ok and absi(game.hidden_in - last) == 1
			last = game.hidden_in
		spots[game.hidden_in] = true
	_check(all_rustled and jumps_ok and hider.hidden and absf(hider.foot_x - game.bushes[game.hidden_in].x) < 1.0,
		"sneaking, every bush rustles at once, and it slips along only to the next bush")
	_check(game.phase == HideAndSeek.Phase.SEEKING and game.prompt_key == "seek.find", "then the player is asked to find it")

	# Clicks: on a bush (its dome), not on its empty corners.
	var b := game.bushes[0]
	var r := b.rect(game.floor_y)
	_check(game.bush_at(Vector2(b.x, r.end.y - 2.0)) == 0 and game.bush_at(Vector2(r.position.x + 1.0, r.position.y + 1.0)) != 0
		and game.bush_at(Vector2(-50.0, -50.0)) == -1, "a click is on a bush inside its dome of blades, not on its corners")

	# A few wrong bushes, then a hint: the right bush rustles now and then by itself.
	for i in range(game.bushes.size()):
		if i != game.hidden_in and game.tries < HideAndSeek.HINT_AFTER:
			game.click_bush(i)
	var hinted := game.tries < HideAndSeek.HINT_AFTER  # (too few bushes to get there)
	for _i in range(roundi((HideAndSeek.HINT_EVERY + 0.5) * 60.0)):
		game.update(1.0 / 60.0)
		hinted = hinted or game.bushes[game.hidden_in].rustle > 0.0
	_check(hinted and game.phase == HideAndSeek.Phase.SEEKING, "after %d wrong bushes the right one gives a little rustle" % HideAndSeek.HINT_AFTER)
	var tries_before := game.tries
	_check(game.click_bush(game.hidden_in) and happened.size() == 1 and happened[0][0] == "found"
		and happened[0][1] == tries_before + 1 and game.prompt_key == "seek.found" and game.rounds == 1,
		"the right bush: found, in so many tries, and the prompt says so")
	_check(not hider.hidden and hider.particles.items.size() > 10, "it pops out and celebrates")
	_play(game, [hider], HideAndSeek.FOUND_SECONDS + 0.2, now, func(g: HideAndSeek) -> bool: return g.phase == HideAndSeek.Phase.HIDING)
	_check(game.phase == HideAndSeek.Phase.HIDING and game.tries == 0 and game.prompt_key == "seek.hiding",
		"a moment later a new round starts")

	# Gestures still work in a game: carried off on the way, it lands and sets off again.
	hider.begin_drag()
	hider.drag_to(hider.foot_x + 200.0, hider.foot_y - 300.0)
	_run([hider], 0.3, now)
	hider.end_drag()
	_check(_play(game, [hider], 30.0, now, func(g: HideAndSeek) -> bool: return g.phase == HideAndSeek.Phase.SNEAKING),
		"carried off on its way to a bush, it lands and hides all the same")
	_check(game.click_bush(game.hidden_in) == false and game.phase == HideAndSeek.Phase.SNEAKING,
		"clicks while it sneaks about only rustle")

	# The dance party does not pull it out of a game, nor make it wander off.
	conductor.pool = func() -> Array[DanceMove]: return settings.built_in_moves()
	conductor.set_party(true)
	_run([hider], 1.0, now)
	_check(not hider.is_dancing() and hider.hidden, "the dance party leaves a mate in a game alone")
	conductor.set_party(false)

	# Nobody playing: after a while it comes out by itself and the game ends.
	_play(game, [hider], 30.0, now, func(g: HideAndSeek) -> bool: return g.phase == HideAndSeek.Phase.SEEKING)
	var finished := [false]
	game.finished.connect(func() -> void: finished[0] = true)
	_play(game, [hider], HideAndSeek.GIVE_UP_SECONDS + 1.0, now, func(g: HideAndSeek) -> bool: return not g.running())
	_check(finished[0] and not game.running() and not hider.playing and not hider.hidden and game.prompt_key == "",
		"left alone for %d s, it comes out and the game ends" % HideAndSeek.GIVE_UP_SECONDS)

	# Moved to another screen mid-game: the game ends.
	var moved := HideAndSeek.new(HideAndSeek.Mode.PLAYER, hider)
	hider.left_x = 1920.0
	hider.right_x = 3840.0
	moved.update(1.0 / 60.0)
	_check(not moved.running() and not hider.playing, "a mate moved to another screen ends the game")
	hider.left_x = 0.0
	hider.right_x = 1600.0

	# Too little floor (a narrow room) for three bushes: no game, nothing changed.
	var cramped := _standing_brain(kori, settings, clock, conductor, 100.0, 9)
	cramped.right_x = 2.0 * MateBrain.EDGE_MARGIN * cramped.height + MateCrowd.half_width(cramped) * 2.0
	var none := HideAndSeek.new(HideAndSeek.Mode.PLAYER, cramped)
	_check(not HideAndSeek.fits(cramped) and not none.running() and none.bushes.is_empty() and not cramped.playing,
		"with no room for three bushes there is no game")
	# A phone-sized room has room for three, smaller.
	var phone := _standing_brain(kori, settings, clock, conductor, 100.0, 9)
	phone.height = 110.0
	phone.right_x = 412.0
	var small := HideAndSeek.new(HideAndSeek.Mode.PLAYER, phone)
	_check(small.running() and small.bushes.size() == 3, "a phone-sized room has three bushes (%d)" % small.bushes.size())
	small.stop()
	# Two mates in a phone-sized room: the bushes may be narrower than they are, but there are three.
	var mate := _standing_brain(library.load_character("remix"), settings, clock, conductor, 300.0, 10)
	mate.right_x = 412.0
	phone.height = 150.0
	mate.height = 150.0
	var pair := HideAndSeek.new(HideAndSeek.Mode.MATES, phone, mate)
	_check(pair.running() and pair.bushes.size() >= 3, "two mates in a phone-sized room have bushes too (%d)" % pair.bushes.size())
	pair.stop()
	library.close_all()


func _test_hide_and_seek_mates() -> void:
	print("Hide and seek: two mates")
	var clock := BeatClock.new()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var conductor := Conductor.new(clock)
	var settings := _quiet_settings()
	var library := CharacterLibrary.new()
	library.workshop = []
	library.scan()
	var hider := _standing_brain(library.load_character("ember"), settings, clock, conductor, 500.0, 21)
	var seeker := _standing_brain(library.load_character("remix"), settings, clock, conductor, 800.0, 22)
	var meet_ups := MeetUps.new(clock, conductor)
	meet_ups.add(hider)
	meet_ups.add(seeker)
	var game := HideAndSeek.new(HideAndSeek.Mode.MATES, hider, seeker)
	var found := []
	game.happened.connect(func(what: String, tries: int) -> void: found.append([what, tries]))
	_check(game.running() and seeker.state == MateBrain.State.SIT and seeker.eyes_shut and game.prompt_key == "seek.counting",
		"the seeker sits down to count, eyes shut, while the other runs off")
	_play(game, [hider, seeker], 1.0, now, func(_g: HideAndSeek) -> bool: return false)
	var shut := seeker.limbs.eye_open
	_check(shut == 0.0 and seeker.state == MateBrain.State.SIT, "counting, its eyes stay shut")
	var hidden := _play(game, [hider, seeker], 20.0, now, func(_g: HideAndSeek) -> bool: return hider.hidden)
	_check(hidden and game.phase == HideAndSeek.Phase.SEEKING, "the hider hides behind a bush")
	_check(seeker.eyes_shut or game._round_time >= HideAndSeek.COUNT_SECONDS, "and the seeker counts to the end, however soon it hid")
	var looked := {}
	var searched := _play(game, [hider, seeker], 60.0, now, func(g: HideAndSeek) -> bool:
		for i in range(g.bushes.size()):
			if g.bushes[i].rustle > 0.0:
				looked[i] = true
		return g.phase == HideAndSeek.Phase.FOUND)
	_check(searched and found.size() == 1 and found[0][0] == "mates_found" and not hider.hidden and not looked.is_empty(),
		"the seeker walks round the bushes, rustling each, until it finds the hider (%d looked at)" % looked.size())
	_check(game.prompt_key == "seek.mate_found" and seeker.particles.items.size() > 5 and hider.particles.items.size() > 5,
		"both celebrate")
	_check(absf(seeker.foot_x - hider.foot_x) > MateCrowd.half_width(seeker) * 0.5,
		"the hider pops out on the far side from the seeker")
	_play(game, [hider, seeker], HideAndSeek.FOUND_SECONDS + 0.2, now, func(g: HideAndSeek) -> bool: return g.phase == HideAndSeek.Phase.HIDING)
	_check(game.hider == seeker and game.seeker == hider and seeker.state == MateBrain.State.WALK and hider.eyes_shut,
		"then they swap: the one who found hides, and the other counts")
	_check(not game.click_bush(0) and game.tries == 0, "a player's click on a bush only rustles it")
	game.stop()
	_check(not hider.playing and not seeker.playing and not hider.eyes_shut and not seeker.eyes_shut and not seeker.hidden,
		"stopped, they both go back to their own lives")
	meet_ups.clear()
	library.close_all()


func _test_hide_and_seek_app() -> void:
	print("Hide and seek: in the app")
	var app := _quiet_app()
	_check(app.hide_and_seek == null, "no game until one is asked for")
	var stage := _stage_on_two_screens(app, 600.0)
	app.stages.append(stage)
	app.meet_ups = MeetUps.new(app.clock, app.conductor)
	_check(app.hide_and_seek_partner(stage) == null, "on its own a mate has nobody to play with")
	# A game that is not on costs nothing a frame: the app's frame has nothing more to do.
	var before := stage.redraw_count
	for i in range(10):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	_check(app.hide_and_seek == null and stage.view.game == null and stage.view.covering_bushes().is_empty(),
		"while no game is on, the mates know nothing of one")

	_check(app.start_hide_and_seek(stage), "the menu's option starts a game")
	var game := app.hide_and_seek
	var view: HideAndSeekView = app.get_node("HideAndSeek")
	_check(game != null and game.running() and stage.view.game == game and view != null,
		"the game, its view, and the mates know of it")
	var windows := 0
	for child in view.get_children():
		if child is Window:
			windows += 1
	_check(windows == game.bushes.size() + 1, "a window for each bush, and one for the prompt (%d)" % windows)
	var first := view.get_child(0) as Window
	var rect := game.bushes[0].rect(game.floor_y)
	_check(Rect2(first.position, first.size).encloses(Rect2(rect.position.floor(), rect.size)),
		"a bush's window holds the whole bush")

	# The mate walking behind a bush has that bush drawn over it in its own window.
	var covered := false
	var drawn_again := false
	for i in range(60 * 20):
		var shown := stage.redraw_count
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		if not stage.view.covering_bushes().is_empty():
			covered = true
			drawn_again = drawn_again or stage.redraw_count > shown
		if stage.brain.hidden:
			break
	_check(covered and drawn_again and stage.brain.hidden, "walking behind bushes it is drawn with them in front, then hides")
	var hidden_picture := stage.view.picture()
	_check(hidden_picture.key[hidden_picture.key.size() - 1] == 1, "hidden, it draws nothing but its leaves")

	# A click on the hidden mate's own window is a click on the bush there.
	while game.phase != HideAndSeek.Phase.SEEKING:
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	# (Where the press is, not where the pointer was last seen: that is only looked up once a frame.)
	var on_bush := Vector2(stage.brain.foot_x, stage.brain.foot_y - 20.0)
	stage.pointer_at = on_bush + Vector2(0.0, -3.0 * stage.brain.height)
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.position = on_bush - Vector2(stage.window.position)
	var pokes := app.achievements.value("pokes")
	stage._unhandled_input(press)
	_check(game.phase == HideAndSeek.Phase.FOUND and not stage.brain.hidden and app.achievements.value("pokes") == pokes
		and app.achievements.value("seek_finds") == 1 and app.achievements.value("seek_first_tries") == 1,
		"a click where it hides finds it (not a poke), and counts for the achievements")
	# Gestures on the found mate are the usual ones.
	var release := InputEventMouseButton.new()
	release.button_index = MOUSE_BUTTON_LEFT
	stage.pointer_at = Vector2(stage.brain.foot_x, stage.brain.foot_y - 40.0)
	stage._unhandled_input(press)
	stage._unhandled_input(release)
	_check(app.achievements.value("pokes") == pokes + 1, "once found, a click is a poke again")
	# Hidden again, its menu (opened from a bush) has only what suits a mate nobody can see.
	while not stage.brain.hidden:
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	var hidden_menu := _menu_texts(stage)
	_check(hidden_menu.has(Labels.text("menu.seek_stop")) and not hidden_menu.has(Labels.text("menu.dance"))
		and not hidden_menu.has(Labels.text("menu.sit")) and hidden_menu.has(Labels.text("menu.quit")),
		"the hidden mate's menu offers Stop hide and seek, not dancing or sitting")

	app.stop_hide_and_seek()
	_check(app.hide_and_seek == null and view.is_queued_for_deletion(), "stopped, the bushes and the prompt go")
	_check(stage.view.game == null and not stage.brain.playing, "and the mate is its own again")

	# Two mates on the same screen can play together; the menu offers it by name.
	var two := _stage_on_two_screens(app, 1200.0)
	app.stages.append(two)
	_check(app.hide_and_seek_partner(stage) == two, "a mate on the same screen is a partner")
	_check(app.start_hide_and_seek(two, stage) and app.hide_and_seek.mode == HideAndSeek.Mode.MATES
		and app.hide_and_seek.seeker == stage.brain, "the menu's other option starts a game for the two")
	app.remove_mate(two)
	_check(app.hide_and_seek == null and not stage.brain.playing, "taking a mate away ends its game")
	stage.window.free()
	app.free()



## Hide and seek left out of the build, or switched off by the player: no trace of it.
func _test_hide_and_seek_switched_off() -> void:
	print("Hide and seek: switched off")
	var original := BuddyConfig.current()
	var app := _quiet_app()
	var one := _stage_on_two_screens(app, 500.0)
	var two := _stage_on_two_screens(app, 1100.0)
	app.stages.append(one)
	app.stages.append(two)
	var play := Labels.text("menu.seek_play")
	var with := Labels.text("menu.seek_mates", {"name": two.character.display_name})
	var texts := _menu_texts(one)
	_check(texts.has(play) and texts.has(with), "out of the box the menu offers both games")
	_check(Features.in_build("hide_and_seek") and Features.in_build("hide_and_seek_mates")
		and HideAndSeek.feature(HideAndSeek.Mode.MATES) == "hide_and_seek_mates", "both are features of their own")

	# The player switches one off on the Settings page: it goes from the menu and cannot start.
	app.settings.hide_and_seek = false
	texts = _menu_texts(one)
	_check(not texts.has(play) and texts.has(with) and not app.start_hide_and_seek(one) and app.hide_and_seek == null,
		"switched off by the player, the game against the player is not offered and does not start")
	app.settings.hide_and_seek = true
	_check(app.start_hide_and_seek(one), "switched back on, it starts")
	app.settings.hide_and_seek = false
	app.apply_settings()
	_check(app.hide_and_seek == null and not one.brain.playing, "switched off in the middle of a game, the game ends")
	app.settings.hide_and_seek = true

	# A build without either: no menu item, no help, no achievement, no Settings row, no game.
	var bare := _build_without(["hide_and_seek", "hide_and_seek_mates"])
	BuddyConfig.use(bare)
	texts = _menu_texts(one)
	var traces := PackedStringArray()
	for text in texts:
		if text == play or text == with or text == Labels.text("menu.seek_stop"):
			traces.append("menu: " + text)
	if app.start_hide_and_seek(one) or app.start_hide_and_seek(two, one) or app.hide_and_seek != null:
		traces.append("a game started")
	var help := ""
	for page in HelpPages.pages():
		help += str(page["text"]) + "\n"
	if help.to_lower().contains("hide and seek") or help.contains("bush"):
		traces.append("help")
	var saved_at := Achievements.save_path
	Achievements.save_path = SCRATCH.path_join("seek_achievements.json")  # (nothing saved there)
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	DirAccess.remove_absolute(Achievements.save_path)
	var a := Achievements.load_all()
	Achievements.save_path = saved_at
	a.persist = false
	for d in a.shown():
		if ["PEEKABOO", "EAGLE_EYED", "PLAYMATES"].has(d.id):
			traces.append("achievement " + d.id)
	a.add("seek_finds")
	a.add("mate_seeks")
	if a.is_unlocked("PEEKABOO") or a.is_unlocked("PLAYMATES"):
		traces.append("an achievement given")
	if not Features.player_switches().filter(func(f: Features.Feature) -> bool: return f.id.begins_with("hide_and_seek")).is_empty():
		traces.append("a Settings switch")
	_check(traces.is_empty(), "a build without hide and seek has no trace of it: %s" % [traces])
	BuddyConfig.use(original)

	# With it, the help tells of it and the achievements name their features.
	var told := ""
	for page in HelpPages.pages():
		told += str(page["text"]) + "\n"
	var goals := {}
	for d in Achievements.load_all().definitions:
		goals[d.id] = d
	_check(told.contains("Play hide and seek") and told.contains("Play hide and seek with...") and not told.contains("@if"),
		"with it, the help tells how to play")
	_check(goals["PEEKABOO"].features == PackedStringArray(["hide_and_seek"]) and goals["EAGLE_EYED"].features == PackedStringArray(["hide_and_seek"])
		and goals["PLAYMATES"].features == PackedStringArray(["hide_and_seek_mates"]), "each achievement names its game")
	one.window.free()
	two.window.free()
	app.free()



# ---- The mates' race ---------------------------------------------------------------------------

func _test_race() -> void:
	print("The mates' race")
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var settings := _quiet_settings()
	var library := CharacterLibrary.new()
	library.workshop = []
	library.scan()
	var kori := library.load_character("kori")
	var one := _standing_brain(kori, settings, clock, conductor, 400.0, 1)
	var two := _standing_brain(library.load_character("remix"), settings, clock, conductor, 800.0, 2)

	# The track: the start line at the bottom middle, the lanes inside to outside, running right.
	var start := MateRace.point_at(0.0, 0)
	var outside := MateRace.point_at(0.0, MateRace.MOST - 1)
	_check(absf(start.x) < 0.001 and start.y > 0.0 and outside.y > start.y and MateRace.heading_at(0.0) == 1
		and MateRace.heading_at(0.5) == -1 and MateRace.point_at(1.25, 2).is_equal_approx(MateRace.point_at(0.25, 2)),
		"the start line is at the bottom middle, the lanes go outwards, and the racers run right, round and back")

	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var race := MateRace.new([["kori", "Kori", one], ["remix", "Remix", two], ["ember", "Ember", null]], 3, rng)
	_check(race.racers.size() == 3 and race.racers[0].lane == 0 and race.racers[2].lane == MateRace.MOST - 1
		and race.phase == MateRace.Phase.COUNTDOWN
		and one.playing and two.playing, "three racers, a lane each, a countdown first, and the mates watch")
	for _i in range(roundi(MateRace.COUNTDOWN_SECONDS * 30.0) - 3):
		race.update(1.0 / 30.0)
	_check(race.phase == MateRace.Phase.COUNTDOWN and race.leading_distance() == 0.0 and race.countdown() == 1,
		"nobody moves until the countdown is over")
	var finished := [false]
	race.finished.connect(func() -> void: finished[0] = true)
	var overtakes := 0
	var leader := ""
	var seconds := 0.0
	while race.running() and seconds < 120.0:
		race.update(1.0 / 30.0)
		seconds += 1.0 / 30.0
		var front := race.standings()[0].name
		if race.phase == MateRace.Phase.RACING and front != leader:
			overtakes += 1
			leader = front
	var places := []
	var times_in_order := true
	for i in range(race.results.size()):
		places.append(race.results[i].place)
		if i > 0 and race.results[i].time < race.results[i - 1].time:
			times_in_order = false
	_check(finished[0] and not race.running() and places == [1, 2, 3] and times_in_order,
		"the race ends with every racer placed, in the order they crossed the line")
	var lap_time := race.results[0].time / race.laps
	_check(lap_time > MateRace.LAP_SECONDS * 0.7 and lap_time < MateRace.LAP_SECONDS * 1.3,
		"a lap takes about %.0f seconds (the winner's took %.1f)" % [MateRace.LAP_SECONDS, lap_time])
	_check(not one.playing and not two.playing, "afterwards the mates go back to doing as they please")
	var winner := race.results[0].brain
	_check(winner == null or winner.particles.items.size() > 5, "the winner, on the desktop, cheers")
	var at := race.clock
	race.update(1.0)
	_check(race.clock == at, "once it is over, a race does nothing at all")

	# Stopped half way (the window closed): everyone placed where they were, the mates let go.
	var cut := MateRace.new([["kori", "Kori", one], ["remix", "Remix", two]])
	for _i in range(30 * 8):
		cut.update(1.0 / 30.0)
	cut.stop()
	_check(not cut.running() and cut.results.size() == 2 and not one.playing, "a race stopped half way ends at once")
	var crowd: Array = []
	for i in range(MateRace.MOST + 3):
		crowd.append(["kori", "Kori %d" % i, null])
	_check(MateRace.new(crowd).racers.size() == MateRace.MOST, "at most %d race at once" % MateRace.MOST)

	# Every buddy that ships can run: with its walking clip, or, drawn in code, its walking pose.
	var lame := PackedStringArray()
	for info in library.available():
		var character := library.load_character(info.id)
		if not character.has_clip("walk") and not character.is_rigged:
			lame.append(info.id)
	_check(library.available().size() >= 16, "every buddy that ships (%d) runs the race; these waddle their picture, having no walking clip: %s" % [
		library.available().size(), lame])

	library.close_all()


## A race that keeps where it wrote each racer's name tag, in the order it drew the racers: the
## start of the tag's line of text, its dark box, and, drawing its shapes with a [KeptBatch], how
## many hats it had drawn by then.
class TagKeepingRace extends RaceView:
	var tags: Array[Vector2] = []
	var boxes: Array[Rect2] = []
	var hats_before: Array[int] = []

	func _draw_tag(canvas: CanvasItem, at: Vector2, tag: String, width: float, tag_size: int, font: Font) -> void:
		tags.append(at)
		boxes.append(Rect2(at + Vector2(-3, -tag_size), Vector2(width + 6, tag_size + TAG_BELOW)))
		var kept := _shapes as KeptBatch
		hats_before.append(kept.drawings.size() if kept != null else -1)
		super._draw_tag(canvas, at, tag, width, tag_size, font)


## A batch that keeps a copy of what it holds each time it is drawn, when it holds anything: each
## drawing's corners, colours and triangles (see _test_race_in_the_app).
class KeptBatch extends ShapeBatch:
	## Each drawing: [its corners, their colours, its triangles (three corners' places each)].
	var drawings: Array = []

	## Keeps a copy, then draws it as ever.
	func draw_on(canvas: CanvasItem) -> void:
		if not is_empty():
			drawings.append([vertices.duplicate(), colors.duplicate(), indices.duplicate()])
		super.draw_on(canvas)


func _test_race_in_the_app() -> void:
	print("The mates' race: in the app")
	var original := BuddyConfig.current()
	var app := _quiet_app()
	var one := _stage_on_two_screens(app, 500.0)
	var two := _stage_on_two_screens(app, 1100.0)
	app.stages.append(one)
	app.stages.append(two)
	_check(_menu_texts(one).has(Labels.text("menu.race")), "a mate's menu offers Race the mates")

	# The window's card: every mate ticked; pick one; start; run it to the end.
	var view := RaceView.new()
	view.setup(app)
	root.add_child(view)
	view.size = Vector2(1000, 620)
	_check(view.picked_stages().size() == 2, "the card lists every mate on the desktop, ticked")
	var none: Array[MateStage] = []
	view.pick(none)
	_check(not view.start_race() and view.race == null, "with nobody ticked, there is no race")
	var just: Array[MateStage] = [two]
	view.pick(just)
	_check(view.start_race() and view.racing() and view.race.racers.size() == 1 and view.race.racers[0].brain == two.brain,
		"Start the race starts one with the mates ticked")
	_check(view.is_processing() and two.brain.playing, "while it runs the view moves it on each frame, and the mate watches")
	var frames := 0
	while view.racing() and frames < 30 * 60:
		view._process(1.0 / 30.0)
		frames += 1
	_check(not view.racing() and not view.is_processing() and view.race.results.size() == 1,
		"at the end it stops: nothing more is done from frame to frame")
	_check(two.view.announcing(), "and the winner says so on the desktop")
	view.show_picker()
	_check(view.picked_stages() == just, "Race again brings the card back")
	view.free()

	# The app opens one window, and closing it stops the race.
	app.open_race()
	_check(app.race_view != null, "the menu item opens the race")
	app.close_race()
	_check(app.race_view == null, "and it closes")

	# Switched off by the player, or left out of the build: no trace.
	app.settings.racing = false
	_check(not _menu_texts(one).has(Labels.text("menu.race")), "switched off by the player, the menu has no race")
	app.open_race()
	_check(app.race_view == null, "and none opens")
	app.settings.racing = true
	BuddyConfig.use(_build_without(["racing"]))
	var help := ""
	for page in HelpPages.pages():
		help += str(page["text"]) + "\n"
	var switches := Features.player_switches().filter(func(f: Features.Feature) -> bool: return f.id == "racing")
	_check(not _menu_texts(one).has(Labels.text("menu.race")) and not help.contains("Race the mates") and switches.is_empty(),
		"a build without the race has no menu item, no help and no Settings switch for it")
	BuddyConfig.use(original)
	help = ""
	for page in HelpPages.pages():
		help += str(page["text"]) + "\n"
	_check(help.contains("Race the mates") and not help.contains("@if"), "with it, the help tells of it")

	# Each racer wears its mate's hat, and only its own: the shapes that hat is made of, as wide as the
	# racer's head, upright on top of it wherever it is on the track, with the back of the hat (a
	# witch's tip) behind it whichever way it runs, and its name tag where it always is, above its head.
	# Three Koris, drawn from pictures, so that the shapes
	# drawn with each racer are its hat alone: one in a witch's hat along the bottom, running right;
	# one without a hat round the right-hand end; one in a crown along the top, running left.
	var third := _stage_on_two_screens(app, 1500.0)
	app.stages.append(third)
	one.set_hat("witch")
	third.set_hat("crown")
	var track := TagKeepingRace.new()
	track.setup(app)
	root.add_child(track)
	track.size = Vector2(1000, 620)
	var drawn := KeptBatch.new()
	track.set("_shapes", drawn)
	track.start_race()
	(one.character as SpriteCharacter).load_now(true)  # (its walking clip, else still being read)
	while track.race.phase == MateRace.Phase.COUNTDOWN:
		track._process(1.0 / 30.0)
	for i in range(track.race.racers.size()):
		track.race.racers[i].distance = [0.06, 0.3, 0.55][i]
	var canvas := Node2D.new()
	track.draw_racers(canvas)
	canvas.free()
	var racer_h := RaceView.RACER_HEIGHT * (track.to_window(Vector2.RIGHT) - track.to_window(Vector2.ZERO)).x
	var back_to_front := track.race.racers.duplicate()
	back_to_front.sort_custom(func(a: MateRace.Racer, b: MateRace.Racer) -> bool:
		return MateRace.point_at(a.distance, a.lane).y < MateRace.point_at(b.distance, b.lane).y)
	var worn := PackedStringArray()
	var hats_drawn := PackedStringArray()
	var astray := 0
	var bare_tag := INF  # (how far the tag of the racer with no hat is from a little above its head)
	for racer: MateRace.Racer in back_to_front:
		var hat := app.stage_of(racer.brain).view.hat
		# (Where its name tag was written: the tags are written in the order the racers are drawn.)
		var tag_at: Vector2 = track.tags[back_to_front.find(racer)] if track.tags.size() == back_to_front.size() else Vector2.INF
		if hat == "":
			bare_tag = tag_at.y - (track.to_window(MateRace.point_at(racer.distance, racer.lane)).y - racer_h * 1.08)
			continue
		worn.append(hat)
		if worn.size() > drawn.drawings.size():
			continue
		var corners: PackedVector2Array = drawn.drawings[worn.size() - 1][0]
		var colours: PackedColorArray = drawn.drawings[worn.size() - 1][1]
		var kori := app.stage_of(racer.brain).character
		var pixels := roundi(kori.hat_width * racer_h)
		var own := ShapeBatch.new()
		HatArt.add(own, hat, pixels, Transform2D.IDENTITY)
		var its_own := colours == own.colors and corners.size() == own.vertices.size()
		# How the hat was put where it is drawn, worked out from three of its corners (the furthest to
		# its front, to its back and up, as it is made, with its back at +x): where the middle of its
		# base went, against where a hat sits on Kori's head (the top of it, where it usually is, and
		# sunk into it a little; give or take a tenth of a height, as the head bobs while it runs), and
		# which way its back and its top point.
		var front := 0
		var back := 0
		var top := 0
		for i in range(own.vertices.size()):
			front = i if own.vertices[i].x < own.vertices[front].x else front
			back = i if own.vertices[i].x > own.vertices[back].x else back
			top = i if own.vertices[i].y < own.vertices[top].y else top
		var put := Transform2D()
		if its_own:
			put = Transform2D(corners[back] - corners[front], corners[top] - corners[front], corners[front]) \
					* Transform2D(own.vertices[back] - own.vertices[front], own.vertices[top] - own.vertices[front],
						own.vertices[front]).affine_inverse()
		var seat := track.to_window(MateRace.point_at(racer.distance, racer.lane)) \
				- Vector2(0.0, kori.hat_height * racer_h - HatArt.SINK * pixels)
		var off := (put.origin - seat).length() / racer_h
		var heading := MateRace.heading_at(racer.distance)
		var behind := signf(put.x.x) == -heading
		var upright := put.y.y > 0.9
		var kept: HatArt.Kept = (track.get("_kept_hats") as Dictionary)[racer.brain]
		var hat_top := INF
		for corner in corners:
			hat_top = minf(hat_top, corner.y)
		# Its name tag where it always is, a little above its head, whatever hat it wears.
		var tag_bottom := tag_at.y + RaceView.TAG_BELOW  # (the bottom of the tag's dark box)
		var head_line := track.to_window(MateRace.point_at(racer.distance, racer.lane)).y - racer_h * 1.08
		var tag_placed := absf(tag_at.y - head_line) < 0.01
		if not its_own or not behind or not upright or off > 0.1 or kept.key != Vector2i(HatArt.HATS.find(hat), pixels) \
				or not tag_placed:
			astray += 1
		hats_drawn.append("%s, running %s: %s, %s, its back %s, %d pixels wide for %d, %.2f heights from where a hat sits on its head, its name tag %.1f pixels above the hat's top (its line at %.1f, %.1f above the head's)"
			% [hat, "right" if heading > 0 else "left", "its own" if its_own else "another's", "upright" if upright else "not upright",
				"behind it" if behind else "in front", kept.key.y, pixels, off, hat_top - tag_bottom, tag_at.y, head_line - tag_at.y])
	# The three side by side on the far straight, in the race window's usual size and in a wide one:
	# their name tags must be a lane apart, as they are, not one written over or into another. (Lifted
	# above a hat where there was room, an inner lane's tag went up into an outer lane's line in the
	# usual size; pressed against the top of the window, all three were on one line in the wide one.)
	var hats_drawn_count := drawn.drawings.size()  # (before the drawings below)
	var tag_lines := []
	var own_lines := true
	for window_size: Vector2 in [Vector2(640, 400), Vector2(1920, 700)]:
		track.size = window_size
		for racer: MateRace.Racer in track.race.racers:
			racer.distance = 0.55
		track.tags.clear()
		canvas = Node2D.new()
		track.draw_racers(canvas)
		canvas.free()
		var lane_gap := (track.to_window(MateRace.point_at(0.55, 1)) - track.to_window(MateRace.point_at(0.55, 0))).length()
		var lines := PackedFloat32Array()
		for at in track.tags:
			lines.append(at.y)
		lines.sort()
		own_lines = own_lines and lines.size() == track.race.racers.size()
		for i in range(1, lines.size()):
			own_lines = own_lines and lines[i] - lines[i - 1] >= lane_gap - 0.01
		tag_lines.append("%dx%d, lanes %.1f apart: %s" % [window_size.x, window_size.y, lane_gap, lines])

	# At the start, one in a witch's hat a lane outside one with none (the lanes set here by hand, as
	# four racers or more have them): the witch's hat, drawn after the other racer, reaches over part
	# of its name tag. The tags are written once every racer and hat is drawn, so no hat hides a name.
	track.size = Vector2(640, 400)
	track.race.racers[0].lane = 3  # (in the witch's hat)
	track.race.racers[1].lane = 2  # (with none: drawn first, the highest on the screen)
	for racer: MateRace.Racer in track.race.racers:
		racer.distance = 0.0
	track.tags.clear()
	track.boxes.clear()
	track.hats_before.clear()
	drawn.drawings.clear()
	canvas = Node2D.new()
	track.draw_racers(canvas)
	canvas.free()
	var reached := 0.0  # (the share of the name tag of the racer with none that the witch's hat reaches over)
	var under := 0  # (hats drawn over a name tag they reach over)
	for i in range(track.boxes.size()):
		var box := track.boxes[i]
		for d in range(drawn.drawings.size()):
			var corners: PackedVector2Array = drawn.drawings[d][0]
			var triangles: PackedInt32Array = drawn.drawings[d][2]
			var reach := Rect2(corners[0], Vector2.ZERO)
			for corner in corners:
				reach = reach.expand(corner)
			if not reach.intersects(box):
				continue
			var over := 0
			var all := 0
			for y in range(floori(box.position.y), ceili(box.end.y)):
				for x in range(floori(box.position.x), ceili(box.end.x)):
					all += 1
					for t in range(0, triangles.size(), 3):
						if Geometry2D.point_is_inside_triangle(Vector2(x + 0.5, y + 0.5), corners[triangles[t]], corners[triangles[t + 1]],
								corners[triangles[t + 2]]):
							over += 1
							break
			if i == 0 and (drawn.drawings[d][1] as PackedColorArray).has(HatArt.WITCH):
				reached = float(over) / maxi(1, all)
			under += 1 if over > 0 and d >= track.hats_before[i] else 0
	var track_boxes := track.boxes.size()
	track.free()
	third.window.free()
	_check(worn == PackedStringArray(["crown", "witch"]) and hats_drawn_count == worn.size() and astray == 0 and absf(bare_tag) < 0.01,
		"each racer runs in its own hat, on its head, turned its way, under its name tag, and one without a hat runs in none, its tag a little above its head too (%d drawn for %s; %.1f off): %s"
			% [hats_drawn_count, worn, bare_tag, hats_drawn])
	_check(own_lines, "racers side by side on the far straight have their name tags a lane apart, in the usual window and a wide one (%s)" % [tag_lines])
	_check(reached > 0.1 and under == 0 and track_boxes == 3,
		"at the start, though a witch's hat reaches over %d%% of the name tag of the racer a lane inside it, no hat is drawn over a racer's name (hats over names: %d)"
		% [roundi(reached * 100.0), under])
	one.window.free()
	two.window.free()
	app.free()

# ---- Fishing ---------------------------------------------------------------------------------

## What the app lets go of is freed: a fishing session that has ended, and the brain of a mate
## that was taken away, up on another program's window, in a hat and colours, with a timer chosen in
## its menu. (Each was once bound to itself in its own connection to the app, which kept it, and all
## it held, for as long as the app ran.) What a mate does still reaches the app.
func _test_nothing_kept_alive() -> void:
	print("Memory: what the app lets go of is freed")
	var app := _quiet_app()
	app.achievements = _fresh_achievements()
	app.meet_ups = MeetUps.new(app.clock, app.conductor)
	for x in [600.0, 1200.0]:
		var each := _stage_on_two_screens(app, x)
		app.stages.append(each)
		app.meet_ups.add(each.brain)
	var stage := app.stages[1]
	var pokes := app.achievements.value("pokes")
	stage.brain.poke()
	_check(app.achievements.value("pokes") == pokes + 1, "what a mate does still counts towards the achievements")
	Fishing.wait_scale = 0.02
	_check(app.start_fishing(stage), "the mate goes fishing")
	var session: WeakRef = weakref(app.fishing_of(stage))
	for i in range(30):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	app.stop_fishing(stage)
	for i in range(60 * 10):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		if app.fishing.is_empty() and app.catches.is_empty():
			break
	Fishing.wait_scale = 1.0
	# (Outside the tree what is queued to be freed never is: the pond's window and its view go
	# here, as they would at the end of the frame.)
	var view := app.get_node_or_null("Fishing")
	if view != null:
		view.free()
	_check(app.fishing.is_empty() and session.get_ref() == null, "a fishing session that has ended is freed")
	# Up on another program's window, in a hat and colours, with a timer chosen in its menu (built as
	# open() builds it, and closed as the real one closes): none of that keeps the mate either.
	app.mate_timers()
	var fake_was := DesktopInfo.fake
	DesktopInfo.fake = {"windows": [_window(7, Rect2i(1000, 600, 600, 300))]}
	app.apply_perching()
	stage.brain.place(1200.0, 300.0)
	stage.brain.drop()
	for _i in range(180):
		_perch_app_frame(app, 1.0 / 60.0)
	stage.set_hat("party")
	stage.set_colour("mint")
	var menu: MateMenu = stage.get("_menu")
	var popup: PopupMenu = menu.call("_new_menu")
	menu.set("_popup", popup)
	menu.call("_build")
	var ten := _submenu_item_id(popup, Labels.text("menu.timer"), Labels.text("menu.timer_minutes", {"minutes": 10}))
	if ten >= 0:
		menu.call("_on_id_pressed", ten)
	menu.call("_closed", popup)
	popup.free()  # (queued to be freed by the menu: see above)
	var countdown: WeakRef = weakref(app.timers.of(stage.brain))
	_check(stage.brain.perched() and stage.view.hat == "party" and stage.view.colour == "mint" and countdown.get_ref() != null
		and menu.get("_popup") == null, "a mate up on a window, in a hat and colours, with a timer chosen in its menu")
	menu = null
	var brain: WeakRef = weakref(stage.brain)
	var window := stage.window
	app.remove_mate(stage)
	stage = null
	window.free()
	_check(app.stages.size() == 1 and brain.get_ref() == null and countdown.get_ref() == null,
		"the brain of a mate that was taken away is freed, and its timer")
	DesktopInfo.fake = fake_was
	# A catch that leant on a mate, then picked up, lets go of that mate: carried, it is out of
	# the physics for good (and its buddy can be taken away while it holds it).
	var leant_on := app.stages[0].brain
	var boot := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(600.0, 700.0), Vector2.ZERO, leant_on.height, leant_on)
	boot.set("_leaning", leant_on)
	boot.set("_leant_on", leant_on)
	boot.carry()
	_check(boot.get("_leaning") == null and boot.get("_leant_on") == null and boot.carried,
		"a catch picked up lets go of the mate it leant on")
	leant_on = null
	app.stages[0].window.free()
	app.library.close_all()
	app.free()


## A brain of [param id] standing at [param x] on a floor at 900, on a screen 1600 wide.
func _fisher(library: CharacterLibrary, id: String, clock: BeatClock, conductor: Conductor, x: float) -> MateBrain:
	var brain := _standing_brain(library.load_character(id), _quiet_settings(), clock, conductor, x)
	brain.update(1.0 / 60.0)
	return brain


## Held up as high as fishing ever holds it (up to the top of a cast), every picture buddy's rod
## keeps clear of its face ("faces" in character.json), in every fishing clip, at the start of it
## and half way through; a buddy whose hands are out to its side still lifts it to land a catch;
## and FishingRod.steepest works the angle out the same either way round.
func _check_rods_clear_of_faces(library: CharacterLibrary, clock: BeatClock, conductor: Conductor) -> void:
	var unsaid := PackedStringArray()
	var crossed := PackedStringArray()
	var held_back := PackedStringArray()
	var lifted := {}
	for info in library.available():
		var character := library.load_character(info.id)
		if not character is SpriteCharacter:
			continue
		var brain := _standing_brain(character, _quiet_settings(), clock, conductor, 800.0)
		var h := brain.height
		var feet := Vector2(brain.foot_x, brain.foot_y)
		for clip: String in [MateBrain.FISH_HOLD_CLIP, MateBrain.FISH_REEL_CLIP]:
			if not (character as SpriteCharacter).faces.has(clip):
				unsaid.append("%s %s" % [info.id, clip])
			# (Where its character.json says the face is, not where the app takes it to be.)
			var face: Vector3 = (character as SpriteCharacter).faces.get(clip, character.face_round(clip))
			var seconds := character.clip_seconds(clip)
			for t: float in [0.0, 0.5 * seconds]:
				brain.set("_clip", clip)
				brain.clip_time = t
				brain.body = BodyPose.identity()
				var flip := -1.0 if brain.facing * character.natural_facing < 0 else 1.0
				var middle := feet + Vector2(flip * character.natural_facing * face.x, -face.y) * h
				var worst := INF
				var at := 0.0
				for angle in range(30, 120, 2):
					# Bent as far as fishing bends it at that angle: reeling in and landing a catch,
					# up to upright; past it only in the whip of a cast (see Fishing._update_casting).
					for bend: float in [0.0, 1.05 * FishingRod.REEL_BEND if angle <= 90 else 0.06]:
						var rod := FishingRod.pose(brain, character, feet, h, float(angle), bend)
						# From the hand on (the handle behind it points away from the face).
						for i in range(4, rod.points.size() - 1):
							var near := Geometry2D.get_closest_point_to_segment(middle, rod.points[i], rod.points[i + 1])
							var gap := near.distance_to(middle) - face.z * h
							if gap < worst:
								worst = gap
								at = angle
				if worst < -0.5:
					crossed.append("%s %s at %.1f s, %d degrees: %.1f px into it" % [info.id, clip, t, at, -worst])
			# Its face never holds the rod back from where it is as it waits (35 degrees) or reels in
			# (60): only from higher than that.
			brain.set("_clip", clip)
			brain.clip_time = 0.0
			var everyday := FishingRod.REEL_ANGLE if clip == MateBrain.FISH_REEL_CLIP else FishingRod.HOLD_ANGLE
			var usual := FishingRod.pose(brain, character, feet, h, everyday, 0.0)
			var usual_along := usual.tip() - usual.points[4]
			if absf(rad_to_deg(atan2(-usual_along.y, absf(usual_along.x))) - everyday) > 0.5:
				held_back.append("%s %s" % [info.id, clip])
			if clip == MateBrain.FISH_REEL_CLIP:
				var rod := FishingRod.pose(brain, character, feet, h, 88.0, 0.0)
				var along := rod.tip() - rod.points[4]
				lifted[info.id] = rad_to_deg(atan2(-along.y, absf(along.x)))
	_check(unsaid.is_empty() and lifted.size() >= 14,
		"every buddy made of pictures (%d) says where its face is in its fishing clips (\"faces\"): %s" % [lifted.size(), unsaid])
	_check(crossed.is_empty(), "held up as high as it goes (up to the top of a cast), no buddy's rod crosses its face: %s" % [crossed])
	_check(held_back.is_empty(), "and no buddy's face holds its rod back as it waits for a bite or reels in: %s" % [held_back])
	_check(lifted.get("kori", 0.0) > 87.0 and lifted.get("dracula", 0.0) > 87.0 and lifted.get("twiga", 90.0) < 80.0
		and lifted.get("hana", 90.0) < 80.0,
		"one whose hands are out to its side still lifts its rod to 88 degrees to land a catch (Kori %.0f, Dracula %.0f), one with them under its chin less (Twiga %.0f, Hana %.0f)"
		% [lifted.get("kori", 0.0), lifted.get("dracula", 0.0), lifted.get("twiga", 0.0), lifted.get("hana", 0.0)])
	# The rule itself: a face right above the hands lets the rod up to where it just misses it; one
	# behind the buddy or below the rod never holds it back; the same either way round.
	var above := FishingRod.steepest(Vector2(0.0, -0.3), Vector3(0.0, 0.65, 0.15), 1.0)
	var just := 90.0 - rad_to_deg(asin((0.15 + FishingRod.WIDTH.x / 2.0) / 0.35))
	var mirrored := FishingRod.steepest(Vector2(-0.18, -0.3), Vector3(0.06, 0.59, 0.21), -1.0)
	var unmirrored := FishingRod.steepest(Vector2(0.18, -0.3), Vector3(0.06, 0.59, 0.21), 1.0)
	_check(is_equal_approx(above, just) and is_inf(FishingRod.steepest(Vector2(0.4, -0.45), Vector3(-0.05, 0.43, 0.18), 1.0))
		and is_inf(FishingRod.steepest(Vector2(0.2, -0.6), Vector3(0.3, 0.3, 0.1), 1.0))
		and FishingRod.steepest(Vector2(0.0, -0.6), Vector3(0.0, 0.62, 0.15), 1.0) == FishingRod.HOLD_ANGLE
		and FishingRod.steepest(Vector2(0.0, -0.3), Vector3(0.3, 0.55, 0.12), 1.0) == FishingRod.HOLD_ANGLE
		and is_equal_approx(mirrored, unmirrored) and mirrored > FishingRod.HOLD_ANGLE and mirrored < 80.0,
		"the rod goes up to where it just misses a face above the hands (%.1f degrees), never lower than it waits at, and is held back by none behind or below (%.1f either way round)" % [above, mirrored])


## Runs [param fishing] (and its brain) for [param seconds] at 60 frames a second; [param also]
## are more brains that move with it, and [param catches] what lies about.
func _fish_for(fishing: Fishing, seconds: float, now: Array, also: Array = [], catches: Array[FishingCatch] = []) -> void:
	for _i in range(roundi(seconds * 60.0)):
		now[0] += 1.0 / 60.0
		fishing.brain.update(1.0 / 60.0)
		for b: MateBrain in also:
			b.update(1.0 / 60.0)
		fishing.update(1.0 / 60.0, [fishing.brain] + also)
		FishingCatch.step(catches, [fishing.brain] + also, 1.0 / 60.0)


func _test_fishing() -> void:
	print("Fishing")
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]

	# Every buddy made of pictures has its own clips for it, each saying where the hand holds the
	# rod, with a hand there to hold it; none of them is taken for a dance.
	var problems := PackedStringArray()
	var pictures := 0
	for info in library.available():
		var character := library.load_character(info.id)
		if not character is SpriteCharacter:
			continue
		pictures += 1
		var buddy := character as SpriteCharacter
		for clip: String in [MateBrain.FISH_HOLD_CLIP, MateBrain.FISH_REEL_CLIP]:
			if not buddy.has_clip(clip):
				problems.append("%s has no %s" % [info.id, clip])
				continue
			var frames := buddy.get_clip(clip).frames(true)
			if frames == null or not frames.has_grip() or frames.grip_colour.a < 1.0:
				problems.append("%s: %s has no grip with a hand at it" % [info.id, clip])
				continue
			# The hand is in the picture, low enough to hold a rod (between a tenth and two thirds of
			# the way up), and in front of the middle rather than behind it.
			var frame := CharacterFrame.new()
			frame.clip = clip
			var grip := buddy.grip(frame)
			var forward := grip.x * buddy.natural_facing
			if not grip.is_finite() or -grip.y < 0.1 or -grip.y > 0.67 or forward < 0.0 or forward > 0.7:
				problems.append("%s: %s grip %s" % [info.id, clip, grip])
		for dance in buddy.dance_clips:
			if dance.id == "dance_" + MateBrain.FISH_HOLD_CLIP or dance.id == "dance_" + MateBrain.FISH_REEL_CLIP:
				problems.append("%s dances %s" % [info.id, dance.id])
	_check(pictures >= 14 and problems.is_empty(), "every buddy made of pictures (%d) holds a rod in its own fishing clips: %s" % [pictures, problems])
	_check_rods_clear_of_faces(library, clock, conductor)
	_check(SpritePackLoader.normalise_key("fish_hold")[0] == "fish_hold" and SpritePackLoader.normalise_key("Fish Reel_10x2")
		== ["fish_reel", 10, 2], "fish_hold and fish_reel are clips for fishing, not dances")

	# "grip" in character.json: read like the anchor, kept when the pack is saved again, and the
	# colour of the picture there taken for the fist.
	var packs := SCRATCH.path_join("grips")
	DirAccess.make_dir_recursive_absolute(packs)
	var sheet := Image.create_empty(40, 60, false, Image.FORMAT_RGBA8)
	sheet.fill_rect(Rect2i(10, 10, 20, 50), Color.ORANGE)
	sheet.fill_rect(Rect2i(26, 28, 8, 8), Color(0.2, 0.4, 1.0))  # a blue hand
	sheet.save_png(packs.path_join("idle.png"))
	sheet.save_png(packs.path_join("fish_hold.png"))
	var manifest := FileAccess.open(packs.path_join("character.json"), FileAccess.WRITE)
	manifest.store_string("{\"faces\": {\"fish_reel\": [0.1, 0.6, 0.2], \"fish_hold\": [0, \"up\", 0.2], \"idle\": [0, 0.6, 0]}, "
		+ "\"clips\": {\"fish_hold\": {\"file\": \"fish_hold.png\", \"anchor\": [20, 60], \"grip\": [30, 32]}, "
		+ "\"fish_reel\": {\"file\": \"idle.png\", \"grip\": \"nonsense\"}}}")
	manifest.close()
	var made: Variant = SpritePackLoader.load_pack("grips", packs)
	var hold_clip: SpriteClip = (made as SpriteCharacter).get_clip("fish_hold").frames(true) if made is SpriteCharacter else null
	var reel_clip: SpriteClip = (made as SpriteCharacter).get_clip("fish_reel").frames(true) if made is SpriteCharacter else null
	_check(hold_clip != null and hold_clip.has_grip() and Vector2(hold_clip.grip_x - hold_clip.anchor_x, hold_clip.grip_y - hold_clip.anchor_y).is_equal_approx(Vector2(10, -28))
		and hold_clip.grip_colour.is_equal_approx(Color(0.2, 0.4, 1.0)) and reel_clip != null and not reel_clip.has_grip(),
		"\"grip\" is read like the anchor, with the colour of the hand there; a value that is not two numbers is ignored")
	var source := SpritePackLoader.ClipSource.new()
	source.file = "fish_hold.png"
	source.has_grip = true
	source.grip = Vector2(30, 32)
	_check(source.to_manifest().get("grip") == [30.0, 32.0], "and it is kept when the pack is saved again (%s)" % [source.to_manifest()])
	var faces: Dictionary = (made as SpriteCharacter).faces if made is SpriteCharacter else {}
	_check(faces.keys() == ["fish_reel"] and (faces["fish_reel"] as Vector3).is_equal_approx(Vector3(0.1, 0.6, 0.2))
		and (made as SpriteCharacter).face_round("fish_reel").is_equal_approx(Vector3(0.1, 0.6, 0.2))
		and (made as SpriteCharacter).face_round("fish_hold").is_equal_approx(Vector3(0.0, 0.5 + CharacterBase.FACE_ABOVE_MOUTH, CharacterBase.FACE_RADIUS)),
		"\"faces\" says where the face is in each fishing clip; one that is not three numbers, or has no size, is ignored, and the face is then taken to be round the mouth (%s)" % [faces])
	if made is SpriteCharacter:
		(made as SpriteCharacter).close()
	var report := PackChecker.report_for_folder(packs)
	_check(report.contains("hand on the rod at") and report.contains("fish_reel has no \"grip\"") and not report.contains("Everything looks good"),
		"Check characters says where each fishing clip's hand is, and which has none (its rod is then propped on a stick)")
	_check(report.contains("does not say where the face is in fish_hold") and not report.contains("where the face is in fish_reel"),
		"and in which a hand on the rod has no face said for it (the rod held up may then cross it)")

	# The rod: held at the grip, pointing the way the buddy faces, as long as the preview tool says.
	var kori := library.load_character("kori") as SpriteCharacter
	kori.load_now(true)
	var brain := _fisher(library, "kori", clock, conductor, 600.0)
	_check(brain.fish(1) and brain.state == MateBrain.State.FISH and brain.facing == 1 and brain.playing, "a buddy takes up its rod, facing the pond")
	brain.update(1.0 / 60.0)
	_check(brain.clip() == MateBrain.FISH_HOLD_CLIP, "and shows its fish_hold clip (%s)" % brain.clip())
	var feet := Vector2(brain.foot_x, brain.foot_y)
	var rod := FishingRod.pose(brain, kori, feet, brain.height, FishingRod.HOLD_ANGLE, 0.0)
	var frame_now := FishingRod.frame_of(brain, brain.height)
	var grip_at := feet + kori.grip(frame_now) * brain.height
	var along := rod.tip() - rod.grip
	_check(rod.held and rod.grip.distance_to(grip_at) < 0.5 and rod.fist.a == 1.0
		and absf(along.length() - FishingRod.LENGTH * brain.height) < 1.0 and along.x > 0.0
		and absf(rad_to_deg(atan2(-along.y, along.x)) - FishingRod.HOLD_ANGLE) < 0.5,
		"the rod is held at the grip, a fist in the hand's colour round it, its tip a height away at 35 degrees")
	brain.face(-1)
	var mirrored := FishingRod.pose(brain, kori, feet, brain.height, FishingRod.HOLD_ANGLE, 0.0)
	_check(mirrored.tip().x < mirrored.grip.x and absf((mirrored.grip.x - feet.x) + (rod.grip.x - feet.x)) < 0.5,
		"facing the other way, the rod and the hand are mirrored")
	brain.face(1)
	var bent := FishingRod.pose(brain, kori, feet, brain.height, FishingRod.REEL_ANGLE, FishingRod.REEL_BEND)
	var straight := FishingRod.pose(brain, kori, feet, brain.height, FishingRod.REEL_ANGLE, 0.0)
	_check(bent.tip().y > straight.tip().y + 0.1 * brain.height, "reeling in, its tip bends down")
	var plain := DrawnCharacterStandIn.new()
	var stand_in := _standing_brain(plain, _quiet_settings(), clock, conductor, 600.0)
	var propped := FishingRod.pose(stand_in, plain, Vector2(600.0, 900.0), 150.0, FishingRod.HOLD_ANGLE, 0.0)
	_check(not propped.held and is_equal_approx(propped.stick_from.y, 900.0) and propped.points[0].y > 890.0 and propped.tip().x > 600.0,
		"a buddy that does not say where its hands are props its rod on a stick in front of it")
	var remix := library.load_character("remix")
	var remix_brain := _standing_brain(remix, _quiet_settings(), clock, conductor, 600.0)
	remix_brain.fish(1)
	_run([remix_brain], 0.5, now)  # (its arm comes up to hold the rod)
	var remix_rod := FishingRod.pose(remix_brain, remix, Vector2(600.0, 900.0), 150.0, FishingRod.HOLD_ANGLE, 0.0)
	_check(remix_rod.held and remix_rod.fist == Color("#f4f5fb") and remix_rod.grip.x > 600.0 + 0.3 * 150.0 and remix_rod.grip.y < 900.0 - 0.3 * 150.0,
		"Remix, drawn in code, holds it out in its glove (%s)" % [remix_rod.grip])
	# A drawn buddy that does not say where its hand is (one made from the template) stands as
	# usual, its rod propped: it does not hold its arm out round nothing.
	var template: CharacterBase = load("res://characters/_templates/drawn_character_template.gd").new()
	var armless := _standing_brain(template, _quiet_settings(), clock, conductor, 900.0)
	armless.fish(1)
	_run([armless], 0.6, now)
	_check(template.is_rigged and not template.grip(FishingRod.frame_of(armless, armless.height)).is_finite() and armless.limbs.arm_r < 50.0,
		"a drawn buddy that does not say where its hand is stands as usual, its rod propped (arm at %.0f degrees)" % armless.limbs.arm_r)
	armless.stop_fishing()
	brain.stop_fishing()
	remix_brain.stop_fishing()
	_check(brain.state == MateBrain.State.IDLE and not brain.playing, "putting the rod down, it is back to itself")

	# Where the pond goes: beside the buddy, clear of its window, on the side with room.
	var wide := _fisher(library, "kori", clock, conductor, 400.0)
	wide.face(1)
	var where := Fishing.plan(wide)
	_check(where.get("side") == 1 and is_equal_approx(float(where.get("x")), 400.0), "room in front: it fishes where it stands, facing the way it faces")
	var at_edge := _fisher(library, "kori", clock, conductor, 1500.0)
	at_edge.face(1)
	where = Fishing.plan(at_edge)
	_check(where.get("side") == -1 and is_equal_approx(float(where.get("x")), 1500.0), "near the screen's edge it fishes the other way")
	var narrow := _fisher(library, "kori", clock, conductor, 230.0)
	narrow.right_x = 540.0
	narrow.place(230.0, 900.0)
	where = Fishing.plan(narrow)
	_check(not where.is_empty() and float(where.get("x")) < 230.0, "on a narrow floor it walks to one end first (%s)" % [where])
	narrow.right_x = 250.0
	_check(Fishing.plan(narrow).is_empty(), "and with no room anywhere, it does not fish")
	var gap := Fishing.pond_gap(wide) * wide.height
	var window_half := maxf(1.7 * wide.height, (kori.aspect_ratio + 1.0) * wide.height) / 2.0
	_check(gap > window_half, "the pond lies clear of the buddy's own window (%.0f past %.0f)" % [gap, window_half])

	# A whole go: it casts, waits a long while with nibbles, gets a bite, reels in, lands its catch,
	# and casts again.
	var fisher := _fisher(library, "kori", clock, conductor, 400.0)
	var fishing := Fishing.new(fisher, _seeded(11))
	var events: Array = []
	fishing.happened.connect(func(what: String, detail: String) -> void: events.append([what, detail]))
	var landed: Array[FishingCatch] = []
	fishing.landed.connect(func(caught: FishingCatch) -> void: landed.append(caught))
	_check(fishing.begin(Fishing.plan(fisher)) and fisher.state == MateBrain.State.FISH and fishing.phase == Fishing.Phase.SETTING_UP,
		"it begins: the buddy takes up its rod and the pond appears")
	_check(fishing.pond.position.x > fisher.foot_x and is_equal_approx(fishing.pond.size.x, Fishing.POND_WIDTH * fisher.height)
		and fishing.pond.end.y > fisher.foot_y, "the pond lies on the floor beside it, coming a little below its feet")
	_fish_for(fishing, 2.2, now, [], landed)
	_check(fishing.phase == Fishing.Phase.WAITING and fishing.cast_out and fishing.pond.has_point(fishing.float_at),
		"it casts, and the float lands in the pond")
	var wait: float = fishing.get("_wait")
	_check(wait >= Fishing.WAIT.x and wait <= Fishing.WAIT.y, "a bite takes a while to come: %.0f seconds this time" % wait)
	var serials := fishing.serial
	var busy_frames := 0
	var nibbles := 0
	var was_under := 0.0
	var waited := 0.0
	var into: float = fishing.get("_t")  # (how long it has waited already)
	while fishing.phase == Fishing.Phase.WAITING and waited < Fishing.WAIT.y + 1.0:
		_fish_for(fishing, 1.0 / 60.0, now, [], landed)
		waited += 1.0 / 60.0
		busy_frames += 1 if fisher.fishing_busy and fishing.phase == Fishing.Phase.WAITING else 0
		if fishing.under > 0.05 and was_under <= 0.05 and fishing.phase == Fishing.Phase.WAITING:
			nibbles += 1
		was_under = fishing.under
	var per_second := (fishing.serial - serials) / maxf(waited, 0.001)
	_check(nibbles >= Fishing.NIBBLES.x and nibbles <= Fishing.NIBBLES.y and fishing.phase == Fishing.Phase.BITING,
		"meanwhile something nibbles (%d times), and then it bites" % nibbles)
	_check(absf(into + waited - wait) <= 1.0 / 30.0, "and the bite comes when it was meant to: %.1f seconds into the wait" % (into + waited))
	_check(per_second <= Fishing.WAITING_FPS + 0.5 and busy_frames == 0,
		"while it waits, what is drawn changes only %.1f times a second, and the app may rest" % per_second)
	_check(fishing.alert > 0.0 and fisher.reeling and fisher.fishing_busy and fisher.clip() == MateBrain.FISH_REEL_CLIP,
		"a bite: a \"!\" over its head, and it starts to reel in, in its fish_reel clip from that very frame")
	# (The rod goes on smoothly from the bite into reeling in: in the first frame of reeling in its
	# tip moves no more than a couple of pixels.)
	var tip_was := FishingRod.tip(fisher, fishing.rod_angle, fishing.rod_bend)
	var first_reel := -1.0
	for i in range(60):
		var phase_was := fishing.phase
		_fish_for(fishing, 1.0 / 60.0, now, [], landed)
		var tip := FishingRod.tip(fisher, fishing.rod_angle, fishing.rod_bend)
		if phase_was == Fishing.Phase.REELING and first_reel < 0.0:
			first_reel = tip.distance_to(tip_was)
		tip_was = tip
	_check(first_reel >= 0.0 and first_reel <= 0.02 * fisher.height,
		"the rod goes on into reeling in without a jump (its tip %.1f px on in the first frame)" % first_reel)
	_check(fishing.phase == Fishing.Phase.REELING and fisher.clip() == MateBrain.FISH_REEL_CLIP and fishing.taut and fishing.under == 1.0,
		"it reels in, in its fish_reel clip, the line taut and the float under")
	var start_x := fishing.hook_at.x
	_fish_for(fishing, Fishing.REEL_SECONDS - 0.6, now, [], landed)
	_check(fishing.hook_at.x < start_x - 0.2 * fisher.height, "what it hooked comes through the water towards the bank")
	_fish_for(fishing, 0.3, now, [], landed)
	_check(fishing.phase == Fishing.Phase.LANDING and fishing.hooked >= 0, "out it comes, on the end of the line")
	_fish_for(fishing, 1.2, now, [], landed)
	var caught_events := events.filter(func(e: Array) -> bool: return e[0] == "catch")
	_check(landed.size() == 1 and caught_events.size() == 1 and fishing.hooked < 0 and ["boot", "coin"].has(caught_events[0][1]),
		"it comes off the hook onto the bank, and the catch is told: %s" % [caught_events])
	# Then it fetches it: it lets it come to rest, puts its rod down and goes up to it (without
	# knocking it), bends down and lifts it into its hands, shakes its head at a boot or cheers at a
	# coin with it there, and the catch vanishes. Back at its spot it takes up its rod, facing the
	# pond again, and casts again.
	var caught: FishingCatch = landed[0]
	var stood := fisher.foot_x
	var phases := {}
	var set_off := false
	var lay_still_first := false
	var lay_at := Vector2.ZERO
	var picked_from := Vector2.INF
	var rod_while_down := false
	var needless_draws := 0  # (the pond's window drawn again with nothing new in it, the rod down)
	var taken_up_float := INF  # (how far the float hangs from under the rod's tip as it takes it up again)
	var held_right := true
	var reacted := false
	var serial_was := fishing.serial
	var down_was := false
	var in_hands := true
	var held_frames := 0
	var walked := 0.0
	for i in range(60 * 12):
		_fish_for(fishing, 1.0 / 60.0, now, [], landed)
		if fishing.phase == Fishing.Phase.TAKING_UP and not phases.has(Fishing.Phase.TAKING_UP):
			taken_up_float = fishing.float_at.distance_to(fishing.hang_point())
		phases[fishing.phase] = true
		if fishing.rod_down() and not set_off:
			set_off = true
			lay_still_first = caught.asleep
			lay_at = caught.pos
		if fishing.phase == Fishing.Phase.PICKING_UP and picked_from == Vector2.INF:
			picked_from = fishing.get("_pick_from")
		if down_was and fishing.rod_down() and fishing.serial != serial_was and fishing.ripples.is_empty() and fishing.drops.is_empty():
			needless_draws += 1
		serial_was = fishing.serial
		down_was = fishing.rod_down()
		# (Its catch in its hands, or away from its spot, it has no rod; and a rod drawn is always
		# in its hand, never propped on a stick, Kori having a grip in each of its clips for it.)
		var rod_drawn := fishing.holding()
		rod_while_down = rod_while_down or (rod_drawn and (fishing.carrying != null or absf(fisher.foot_x - stood) > 0.1 * fisher.height))
		if rod_drawn and not FishingRod.pose(fisher, fisher.get_character(), Vector2(fisher.foot_x, fisher.foot_y), fisher.height, fishing.rod_angle, fishing.rod_bend).held:
			rod_while_down = true
		if fishing.phase == Fishing.Phase.CHEERING and fishing.carrying != null and caught.picked < 0.0:
			held_frames += 1
			in_hands = in_hands and caught.pos.distance_to(fishing.held_at()) < 1.0
			# (Where Kori's hand is in its clip, mirrored the way it faces: the catch hangs just below.)
			var grip := kori.grip(FishingRod.frame_of(fisher, fisher.height))
			var hand := Vector2(fisher.foot_x, fisher.foot_y) + Vector2(grip.x * fisher.facing * kori.natural_facing, grip.y) * fisher.height
			held_right = held_right and absf(caught.pos.x - hand.x) < 0.15 * fisher.height and caught.pos.y > hand.y - 0.1 * fisher.height \
					and caught.pos.y < hand.y + 0.3 * fisher.height and caught.pos.y < fisher.floor_y - 0.15 * fisher.height
			reacted = reacted or (float(fisher.get("_refuse_t")) < 0.8 if caught.kind == FishingCatch.Kind.BOOT else float(fisher.get("_poke_t")) < 0.9)
		walked = maxf(walked, absf(fisher.foot_x - stood))
		if fishing.phase == Fishing.Phase.WAITING:
			break
	_check(set_off and lay_still_first and picked_from.distance_to(lay_at) < 1.0 and phases.has(Fishing.Phase.FETCHING)
		and phases.has(Fishing.Phase.PICKING_UP),
		"then it fetches its catch: once that has come to rest it puts its rod down and goes up to it, without knocking it (%.0f px from its spot)" % walked)
	_check(needless_draws == 0, "with its rod put down, the pond's window is drawn again only when the pond changes (%d times with nothing new)" % needless_draws)
	_check(held_right and reacted, "it holds it up off the floor, hanging just below its hand (where its clip has it), and %s" % [
			"cheers (a hop)" if caught.kind == FishingCatch.Kind.COIN else "shakes its head"])
	_check(phases.has(Fishing.Phase.CHEERING) and held_frames > 30 and in_hands and caught.gone() and fishing.carrying == null and not rod_while_down,
		"it lifts it into its hands, %s with it there, and the catch vanishes (its rod is not drawn meanwhile)" % [
			"cheers" if caught.kind == FishingCatch.Kind.COIN else "shakes its head"])
	_check(taken_up_float < 0.5, "the frame it takes up its rod again, the float hangs from its tip, in its hand (%.1f px off)" % taken_up_float)
	_check(fishing.phase == Fishing.Phase.WAITING and phases.has(Fishing.Phase.TAKING_UP) and absf(fisher.foot_x - stood) <= 0.05 * fisher.height
		and fisher.facing == fishing.side and fishing.holding(), "back at its spot, facing the pond, it takes up its rod and casts again")

	# Only boots and coins, coins rarer.
	var kinds := {}
	for i in range(200):
		var each := Fishing.new(fisher, _seeded(1000 + i))
		each.call("_bite")
		kinds[each.get("_kind")] = int(kinds.get(each.get("_kind"), 0)) + 1
	_check(kinds.size() == 2 and int(kinds.get(FishingCatch.Kind.BOOT, 0)) > int(kinds.get(FishingCatch.Kind.COIN, 0))
		and int(kinds.get(FishingCatch.Kind.COIN, 0)) > 40, "only boots and coins come up, boots more often: %s" % [kinds])

	# Taken away from the pond (carried off), it packs up; so it does when stopped.
	fisher.begin_drag()
	_fish_for(fishing, Fishing.PACK_SECONDS + 0.2, now, [], landed)
	_check(not fishing.running() and fishing.grown == 0.0 and not fisher.playing and fisher.state == MateBrain.State.DRAG,
		"picked up while fishing, it lets go of its rod and the pond dries up")
	fisher.end_drag()
	_run([fisher], 1.0, now)
	var again := Fishing.new(fisher, _seeded(3))
	again.begin(Fishing.plan(fisher))
	_fish_for(again, 3.0, now)
	again.stop()
	_fish_for(again, Fishing.PACK_SECONDS + 0.2, now)
	_check(not again.running() and fisher.state == MateBrain.State.IDLE, "and stopped, it puts its rod away")

	# While it fishes: a click hops, a pat brings hearts, a treat waits (its hands are full).
	var busy := _fisher(library, "kori", clock, conductor, 400.0)
	var session := Fishing.new(busy, _seeded(5))
	session.begin(Fishing.plan(busy))
	_fish_for(session, 3.0, now)
	busy.poke()
	var petted := busy.pet()
	_check(busy.state == MateBrain.State.FISH and petted and not busy.feed() and session.running(),
		"fishing, a click and a pat leave it fishing, and it takes no treat")
	busy.remind(MateBrain.ACT_DANCE)
	_fish_for(session, 0.1, now)
	_check(busy.state == MateBrain.State.FISH, "a break reminder catches the eye with a hop, and it fishes on")

	# Other mates walking along turn round at the pond's edge.
	var walker := _fisher(library, "remix", clock, conductor, 1400.0)
	walker.walk_to(300.0)
	var reached := INF
	for i in range(60 * 8):
		_fish_for(session, 1.0 / 60.0, now, [walker])
		if walker.foot_x > session.pond.position.x - 5.0:
			reached = minf(reached, walker.foot_x - MateCrowd.half_width(walker))
	_check(reached >= session.pond.end.x - 0.05 * walker.height, "another mate walking that way turns round at the pond's edge (%.0f past it)" % (session.pond.end.x - reached))
	session.stop()
	_fish_for(session, 1.0, now)
	library.close_all()


## A drawn character that says nothing about its hands, for the checks.
class DrawnCharacterStandIn extends CharacterBase:
	func _init() -> void:
		id = "stand_in"
		display_name = "Stand-in"


func _seeded(seed: int) -> RandomNumberGenerator:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	return rng


func _test_fishing_catches() -> void:
	print("Fishing: what lies about")
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var mate := _standing_brain(library.load_character("kori"), _quiet_settings(), clock, conductor, 300.0)
	mate.update(1.0 / 60.0)
	var h := 150.0
	var run := func(catches: Array[FishingCatch], seconds: float, brains: Array) -> void:
		for i in range(roundi(seconds * 60.0)):
			for b: MateBrain in brains:
				b.update(1.0 / 60.0)
			FishingCatch.step(catches, brains, 1.0 / 60.0)

	# A boot thrown up: it falls, bounces, tumbles and comes to rest on the floor, never through it.
	var lowest := -INF
	var rested := 0
	var upright := 0
	var topsy := 0
	var throws := _seeded(99)
	for i in range(20):
		var boot := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(800.0, 700.0), Vector2(throws.randf_range(-300.0, 300.0), -200.0), h, mate, _seeded(i))
		var one: Array[FishingCatch] = [boot]
		for k in range(60 * 6):
			FishingCatch.step(one, [], 1.0 / 60.0)
			for p in boot.corners_now():
				lowest = maxf(lowest, p.y)
		rested += 1 if boot.asleep else 0
		upright += 1 if absf(wrapf(boot.angle, -PI, PI)) < 0.1 else 0
		topsy += 1 if absf(wrapf(boot.angle, -PI, PI)) > 2.8 else 0
	_check(rested == 20 and lowest <= mate.floor_y + 2.0, "a boot thrown up falls, bounces and comes to rest, never through the floor (%d of 20 at rest, lowest %.1f)" % [rested, lowest - mate.floor_y])
	_check(upright >= 6 and topsy == 0, "many come to rest standing on their soles, as drawn (%d of 20), and none on its top" % upright)
	# At a low frame rate too, a boot only comes to rest where it can lie: never balanced on a corner,
	# part of the way through tipping over.
	var tipping := PackedStringArray()
	for i in range(40):
		var boot := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(800.0, 700.0), Vector2(throws.randf_range(-300.0, 300.0), -200.0), h, mate, _seeded(200 + i))
		var one: Array[FishingCatch] = [boot]
		for k in range(20 * 8):
			FishingCatch.step(one, [], 1.0 / 20.0)
		var lo := INF
		var hi := -INF
		for p in boot.corners_now():
			if p.y >= mate.floor_y - 2.0:
				lo = minf(lo, p.x)
				hi = maxf(hi, p.x)
		if boot.asleep and (boot.pos.x < lo or boot.pos.x > hi):
			tipping.append("%.0f degrees" % rad_to_deg(wrapf(boot.angle, -PI, PI)))
	_check(tipping.is_empty(), "at 20 frames a second too, every boot comes to rest with its weight over what it stands on: %s" % [tipping])

	# A coin rolls, and comes to rest standing, a face to the front.
	var coin := FishingCatch.make(FishingCatch.Kind.COIN, Vector2(800.0, 800.0), Vector2(250.0, -100.0), h, mate, _seeded(2))
	var coins: Array[FishingCatch] = [coin]
	var rolled := 0.0
	for k in range(60 * 8):
		var before := coin.angle
		FishingCatch.step(coins, [], 1.0 / 60.0)
		rolled += absf(coin.angle - before)
	var faced := absf(fmod(absf(coin.turn), PI))
	_check(coin.asleep and rolled > 1.0 and (faced < 0.05 or faced > PI - 0.05) and absf(coin.pos.y + coin.size * 0.5 - mate.floor_y) < 0.5,
		"a coin rolls along, and comes to rest standing, a face to the front (rolled %.1f)" % rolled)

	# The screen's edges keep them in.
	var walled := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(1580.0, 800.0), Vector2(2000.0, -100.0), h, mate, _seeded(4))
	var walled_list: Array[FishingCatch] = [walled]
	var furthest := -INF
	for k in range(60 * 5):
		FishingCatch.step(walled_list, [], 1.0 / 60.0)
		for p in walled.corners_now():
			furthest = maxf(furthest, p.x)
	_check(furthest <= mate.right_x + 2.0, "the screen's edge keeps it in (%.1f past it)" % (furthest - mate.right_x))

	# Two do not lie inside each other.
	var pile: Array[FishingCatch] = [
		FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(900.0, 600.0), Vector2.ZERO, h, mate, _seeded(6)),
		FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(905.0, 450.0), Vector2.ZERO, h, mate, _seeded(7)),
	]
	run.call(pile, 6.0, [])
	_check(pile[0].pos.distance_to(pile[1].pos) > 0.5 * (pile[0].reach() + pile[1].reach()), "two boots do not lie inside each other")

	# A boot dropped on a mate's head bounces off it, and the mate wobbles.
	var events: Array = []
	var bumped := false
	var head := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(mate.foot_x, mate.foot_y - 2.2 * h), Vector2(0.0, 300.0), h, mate, _seeded(8))
	var on_head: Array[FishingCatch] = [head]
	var mate_bump_before: float = mate.get("_bump_t")
	for k in range(60 * 3):
		mate.update(1.0 / 60.0)
		FishingCatch.step(on_head, [mate], 1.0 / 60.0)
		bumped = bumped or float(mate.get("_bump_t")) < 0.1
	var hw := MateCrowd.half_width(mate)
	_check(bumped and absf(head.pos.x - mate.foot_x) >= hw * 0.8 and head.asleep,
		"a boot landing on a mate's head bounces off, the mate wobbles, and the boot lies beside it")

	# A mate walking into a boot pushes it along.
	var lying := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(700.0, 860.0), Vector2.ZERO, h, mate, _seeded(9))
	var lying_list: Array[FishingCatch] = [lying]
	run.call(lying_list, 2.0, [])
	var lying_x := lying.pos.x
	mate.place(450.0, mate.floor_y)
	mate.walk_to(1200.0)
	run.call(lying_list, 4.0, [mate])
	_check(lying.pos.x > lying_x + 0.3 * h, "a mate walking into a boot pushes it along (%.0f pixels)" % (lying.pos.x - lying_x))

	# Clicks: a boot is kicked away from the click, a coin picked up.
	var kicked := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(1000.0, 860.0), Vector2.ZERO, h, mate, _seeded(10))
	var kicked_list: Array[FishingCatch] = [kicked]
	run.call(kicked_list, 2.0, [])
	var was := kicked.pos
	_check(kicked.asleep and kicked.hit(was) and not kicked.hit(was + Vector2(0.0, -0.6 * h)), "a boot lying still can be clicked, on the boot only")
	kicked.click(was + Vector2(10.0, 0.0))
	_check(not kicked.asleep and kicked.vel.x < 0.0 and kicked.vel.y < 0.0, "clicked on its right, it is kicked up and to the left")
	var picked := FishingCatch.make(FishingCatch.Kind.COIN, Vector2(1100.0, 860.0), Vector2.ZERO, h, mate, _seeded(11))
	var picked_list: Array[FishingCatch] = [picked]
	run.call(picked_list, 2.0, [])
	_check(picked.click(picked.pos), "a coin clicked is picked up")
	run.call(picked_list, FishingCatch.PICKED_SECONDS + 0.1, [])
	_check(picked_list.is_empty(), "and goes, with a sparkle")

	# Left alone, they fade after a while; and not too many lie about at once.
	var old := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(1000.0, 860.0), Vector2.ZERO, h, mate, _seeded(12))
	var old_list: Array[FishingCatch] = [old]
	run.call(old_list, 2.0, [])
	_check(old.asleep and not old.moving(), "a catch lying still asks for nothing to be drawn")
	run.call(old_list, FishingCatch.REST_SECONDS + FishingCatch.FADE_SECONDS + 0.2, [])
	_check(old_list.is_empty(), "left alone, it fades away after %d seconds" % roundi(FishingCatch.REST_SECONDS))
	var crowd: Array[FishingCatch] = []
	for i in range(FishingCatch.MOST + 3):
		crowd.append(FishingCatch.make(FishingCatch.Kind.COIN, Vector2(100.0 + i * 120.0, 860.0), Vector2.ZERO, h, mate, _seeded(20 + i)))
	FishingCatch.step(crowd, [], 1.0 / 60.0)
	var fading := crowd.filter(func(c: FishingCatch) -> bool: return c.fading >= 0.0)
	_check(fading.size() == 3 and crowd.find(fading[0]) == 0, "at most %d lie about: the oldest go first" % FishingCatch.MOST)
	library.close_all()

## The catches among mates and each other, at any frame rate: a mate dancing across one, a heap of
## them beside a still mate, one that never settles, a mate swept fast into one, one lying on
## another that is kicked away, and the floor moving under them.
func _test_fishing_catches_more() -> void:
	print("Fishing: what lies about, among mates and each other")
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var h := 150.0

	# A mate dancing across the floor (a move that travels) pushes a boot along, rather than
	# dancing through it.
	var dancer := _standing_brain(library.load_character("kori"), _quiet_settings(), clock, conductor, 600.0)
	dancer.update(1.0 / 60.0)
	var strut: Array[DanceMove] = []
	for m in dancer.available_moves():
		if m.id == "strut":
			strut.append(m)
	var boot := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(600.0 + 0.6 * h, 860.0), Vector2.ZERO, h, dancer, _seeded(4))
	var lying: Array[FishingCatch] = [boot]
	for i in range(180):
		FishingCatch.step(lying, [], 1.0 / 60.0)
	var was := boot.pos
	dancer.face(1)
	dancer.start_dance(strut)
	var through := false
	for i in range(60 * 6):
		now[0] += 1.0 / 60.0
		dancer.update(1.0 / 60.0)
		FishingCatch.step(lying, [dancer], 1.0 / 60.0)
		through = through or boot.pos.x < dancer.foot_x
	_check(not strut.is_empty() and boot.pos.x > was.x + 20.0 and not through,
		"a mate dancing across the floor pushes a boot along, rather than dance through it (%.0f px)" % (boot.pos.x - was.x))

	# Catches flicked one after another at a still mate, into a heap beside it: every one comes to
	# rest, so the app may rest too, at 60 frames a second or 30.
	for fps: int in [60, 30]:
		var mate := _standing_brain(library.load_character("kori"), _quiet_settings(), clock, conductor, 600.0)
		mate.update(1.0 / 60.0)
		var heap: Array[FishingCatch] = []
		for k in range(8):
			heap.append(FishingCatch.make(FishingCatch.Kind.COIN if k % 3 == 1 else FishingCatch.Kind.BOOT,
				Vector2(600.0 + 1.1 * h, 700.0), Vector2(-0.8 * h, -1.3 * h), h, mate, _seeded(30 + k)))
			for i in range(fps):
				FishingCatch.step(heap, [mate], 1.0 / fps)
		var settled := -1.0
		for i in range(fps * 20):
			FishingCatch.step(heap, [mate], 1.0 / fps)
			if heap.all(func(c: FishingCatch) -> bool: return not c.moving()):
				settled = i / float(fps)
				break
		_check(settled >= 0.0 and heap.size() == 8 and heap.all(func(c: FishingCatch) -> bool: return c.vel == Vector2.ZERO),
			"a heap of catches beside a still mate all come to rest, at %d frames a second (%.1f s after the last), and lie still" % [fps, settled])

	# One wedged between the screen's edge and a still mate, off the floor, comes to rest there too
	# (it is held up as well as on the floor), and falls when the mate walks off; and so does a boot
	# thrown at the screen's edge, leaning on it.
	var wedged := PackedStringArray()
	for kind: FishingCatch.Kind in [FishingCatch.Kind.COIN, FishingCatch.Kind.BOOT]:
		for s in range(4):
			var m := _standing_brain(library.load_character("kori"), _quiet_settings(), clock, conductor, 0.0)
			m.update(1.0 / 60.0)
			var hw := MateCrowd.half_width(m)
			m.place(m.left_x + hw + (0.2 + 0.03 * s) * h * (0.5 if kind == FishingCatch.Kind.COIN else 1.0), m.floor_y)
			m.update(1.0 / 60.0)
			var gap := m.foot_x - hw - m.left_x
			var c := FishingCatch.make(kind, Vector2(m.left_x + 0.5 * gap, m.foot_y - 1.3 * h), Vector2.ZERO, h, m, _seeded(800 + s))
			var in_gap: Array[FishingCatch] = [c]
			var t := 0.0
			while t < 10.0 and c.moving():
				now[0] += 1.0 / 60.0
				m.update(1.0 / 60.0)
				FishingCatch.step(in_gap, [m], 1.0 / 60.0)
				t += 1.0 / 60.0
			var rested := not c.moving()
			var off_floor := _lowest_of(c) < m.floor_y - 2.0
			m.walk_to(m.foot_x + 3.0 * h)
			for i in range(60 * 6):
				now[0] += 1.0 / 60.0
				m.update(1.0 / 60.0)
				FishingCatch.step(in_gap, [m], 1.0 / 60.0)
			var on_floor_now := _lowest_of(c) >= m.floor_y - 2.0
			if not rested or not on_floor_now:
				wedged.append("%s %d: %s, then %s" % [FishingCatch.Kind.keys()[kind], s, "at rest" if rested else "still moving after 10 s",
					"on the floor" if on_floor_now else "still off the floor"])
			elif not off_floor:
				wedged.append("%s %d: never wedged (it came to rest on the floor)" % [FishingCatch.Kind.keys()[kind], s])
	for fps: int in [60, 30]:
		for s in range(6):
			var thrown_at: Array[FishingCatch] = [FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(dancer.right_x - 150.0, 750.0),
				Vector2(300.0 + 50.0 * s, -150.0), h, dancer, _seeded(700 + s))]
			var t := 0.0
			while t < 10.0 and thrown_at[0].moving():
				FishingCatch.step(thrown_at, [], 1.0 / fps)
				t += 1.0 / fps
			if thrown_at[0].moving():
				wedged.append("a boot thrown at the edge at %d fps" % fps)
	_check(wedged.is_empty(), "one wedged between the screen's edge and a still mate comes to rest there, and falls when the mate walks off; one thrown at the edge comes to rest against it: %s" % [wedged])

	# Each comes to rest at the app's lowest frame rates too (a frame long enough used to keep a coin
	# bouncing on the floor for ever).
	var slow_ones := PackedStringArray()
	for fps: int in [30, 20]:
		for k in range(10):
			var kind := FishingCatch.Kind.COIN if k % 2 == 0 else FishingCatch.Kind.BOOT
			var alone: Array[FishingCatch] = [FishingCatch.make(kind, Vector2(800.0, 700.0), Vector2((k - 5) * 40.0, -200.0), h, dancer, _seeded(50 + k))]
			var t := 0.0
			while t < 10.0 and alone[0].moving():
				FishingCatch.step(alone, [], 1.0 / fps)
				t += 1.0 / fps
			if alone[0].moving():
				slow_ones.append("%s at %d fps" % [FishingCatch.Kind.keys()[kind], fps])
	_check(slow_ones.is_empty(), "every boot and coin comes to rest within 10 seconds at 30 or 20 frames a second: %s" % [slow_ones])

	# One kept moving all the same fades away in the end.
	var restless := FishingCatch.make(FishingCatch.Kind.COIN, Vector2(800.0, 860.0), Vector2.ZERO, h, dancer, _seeded(40))
	var nudged: Array[FishingCatch] = [restless]
	var waited := 0.0
	while waited < FishingCatch.LONGEST_SECONDS + FishingCatch.FADE_SECONDS + 1.0 and not nudged.is_empty():
		restless.vel.x = 0.5 * h
		restless.call("_wake")
		FishingCatch.step(nudged, [], 1.0 / 30.0)
		waited += 1.0 / 30.0
	_check(nudged.is_empty(), "one kept moving all the same fades away in the end, after %d seconds" % roundi(FishingCatch.LONGEST_SECONDS))

	# However fast a mate goes (swept along with the mouse), a catch it knocks goes no faster than
	# FASTEST heights a second, so it cannot pass through the next mate between two frames.
	var sweeper := _standing_brain(library.load_character("kori"), _quiet_settings(), clock, conductor, 300.0)
	sweeper.update(1.0 / 60.0)
	var hit := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(500.0, 860.0), Vector2.ZERO, h, sweeper, _seeded(41))
	var target: Array[FishingCatch] = [hit]
	for i in range(120):
		FishingCatch.step(target, [], 1.0 / 60.0)
	sweeper.begin_drag()
	var fastest := 0.0
	for i in range(20):
		now[0] += 1.0 / 60.0
		sweeper.drag_to(300.0 + i * 70.0, sweeper.floor_y)
		sweeper.update(1.0 / 60.0)
		FishingCatch.step(target, [sweeper], 1.0 / 60.0)
		fastest = maxf(fastest, hit.vel.length() / h)
	sweeper.end_drag()
	_check(fastest > 1.0 and fastest <= FishingCatch.FASTEST + 0.5,
		"a mate swept fast into a boot sends it flying, but no faster than %.0f heights a second (%.1f)" % [FishingCatch.FASTEST, fastest])
	# And one going that fast does not go through the thinnest buddy, even at 30 frames a second.
	var through_thin := 0
	for s in range(10):
		var thin := _standing_brain(library.load_character("ember"), _quiet_settings(), clock, conductor, 800.0)
		thin.update(1.0 / 30.0)
		var flung: Array[FishingCatch] = [FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(thin.foot_x - h - s * 3.0, thin.foot_y - 0.3 * h),
			Vector2(FishingCatch.FASTEST * h, -0.5 * h), h, thin, _seeded(s))]
		for i in range(60):
			thin.update(1.0 / 30.0)
			FishingCatch.step(flung, [thin], 1.0 / 30.0)
		through_thin += 1 if flung[0].pos.x > thin.foot_x else 0
	_check(through_thin == 0, "a boot going that fast never goes through the thinnest buddy, Ember, at 30 frames a second (%d of 10 did)" % through_thin)

	# A coin asleep on a boot wakes, and falls, when the boot is kicked away.
	var under := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(800.0, 860.0), Vector2.ZERO, h, dancer, _seeded(42))
	var pile: Array[FishingCatch] = [under]
	for i in range(180):
		FishingCatch.step(pile, [], 1.0 / 60.0)
	var on_top := FishingCatch.make(FishingCatch.Kind.COIN, under.pos, Vector2.ZERO, h, dancer, _seeded(43))
	on_top.pos.y -= (under.reach() + on_top.reach()) * 0.82 + 1.0  # (set down on it gently)
	on_top.turn_speed = 0.0
	pile.append(on_top)
	for i in range(240):
		FishingCatch.step(pile, [], 1.0 / 60.0)
	var resting := on_top.asleep and under.asleep and on_top.pos.y < under.pos.y - 0.1 * h
	under.fading = FishingCatch.FADE_SECONDS  # (gone, without a knock)
	for i in range(10):
		FishingCatch.step(pile, [], 1.0 / 60.0)
	var woke := not on_top.asleep
	for i in range(240):
		FishingCatch.step(pile, [], 1.0 / 60.0)
	_check(resting and woke and on_top.pos.y > dancer.floor_y - 0.6 * on_top.size,
		"a coin asleep on a boot wakes and falls to the floor when the boot goes from under it")

	# Let go just above the floor, a catch does not bounce: a rebound that slow would rise less than
	# a pixel, and keep it from settling.
	var bounced := PackedStringArray()
	for kind: FishingCatch.Kind in [FishingCatch.Kind.BOOT, FishingCatch.Kind.COIN]:
		var low := FishingCatch.make(kind, Vector2(700.0, dancer.floor_y - 0.5 * h * FishingCatch.COIN_SIZE), Vector2.ZERO, h, dancer, _seeded(45))
		low.spin = 0.0
		low.angle = 0.0
		var drop: Array[FishingCatch] = [low]
		var landed := false
		for i in range(60):
			FishingCatch.step(drop, [], 1.0 / 60.0)
			landed = landed or low.get("_on_floor")
			if landed and low.vel.y < -1.0:
				bounced.append("%s at %.0f px a second" % [FishingCatch.Kind.keys()[kind], -low.vel.y])
				break
	_check(bounced.is_empty(), "let go just above the floor, a boot or a coin lands without bouncing: %s" % [bounced])

	# The floor raised (in Settings, or a room laid out again): what lies about is lifted onto it.
	var lifter := _standing_brain(library.load_character("kori"), _quiet_settings(), clock, conductor, 300.0)
	var low := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(800.0, 860.0), Vector2.ZERO, h, lifter, _seeded(44))
	var floor_list: Array[FishingCatch] = [low]
	for i in range(180):
		FishingCatch.step(floor_list, [lifter], 1.0 / 60.0)
	lifter.floor_y = 700.0
	lifter.place(300.0, 700.0)
	for i in range(180):
		FishingCatch.step(floor_list, [lifter], 1.0 / 60.0)
	var bottom := -INF
	for p in low.corners_now():
		bottom = maxf(bottom, p.y)
	_check(is_equal_approx(low.floor_y, 700.0) and absf(bottom - 700.0) < 3.0 and low.asleep,
		"the floor raised, what lies about is lifted onto it, and lies there (%.0f)" % bottom)
	library.close_all()


## Achievements with nothing done yet, whatever this computer has saved, and saving nothing.
func _fresh_achievements() -> Achievements:
	var a := Achievements.new()
	a.read_list(Achievements.LIST_FILE)
	a.persist = false
	return a


## How far down [param c] reaches (its lowest corner, or the bottom of a coin), in the mates' units.
func _lowest_of(c: FishingCatch) -> float:
	var lowest := -INF
	for p in c.corners_now():
		lowest = maxf(lowest, p.y)
	return lowest


## The name an achievement is shown by.
func _achievement_name(a: Achievements, id: String) -> String:
	for d in a.definitions:
		if d.id == id:
			return d.shown_name()
	return ""


func _test_fishing_app() -> void:
	print("Fishing: in the app")
	var app := _quiet_app()
	app.achievements = _fresh_achievements()
	var stage := _stage_on_two_screens(app, 600.0)
	app.stages.append(stage)
	app.meet_ups = MeetUps.new(app.clock, app.conductor)
	var texts := _menu_texts(stage)
	_check(texts.has("Go fishing") and not texts.has("Stop fishing"), "the menu has Go fishing")
	var before := stage.redraw_count
	for i in range(10):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	_check(app.fishing.is_empty() and app.get_node_or_null("Fishing") == null and stage.view.fishing == null,
		"while nobody fishes, nothing is done for it")
	Fishing.wait_scale = 0.02
	_check(app.start_fishing(stage), "Go fishing sends the mate fishing")
	var session := app.fishing_of(stage)
	var view: FishingView = app.get_node_or_null("Fishing")
	_check(session != null and stage.view.fishing == session and view != null, "the fishing, its view, and the mate's view know of it")
	texts = _menu_texts(stage)
	_check(texts.has("Stop fishing") and not texts.has("Go fishing") and not texts.has("Give a treat"),
		"while it fishes, the menu has Stop fishing, and no treats")
	var resting := 0
	var busy := 0
	var ponds := 0
	var pond_window: Window = null
	var beside := false
	var own_window := false  # a catch lying on the bank has a window of its own...
	var hidden_in_hands := false  # ...which hides once it is in the buddy's hands (the buddy draws it)
	var outside := 0.0  # (how far the catch in its hands ever reached out of the buddy's window)
	var handed_over := ""  # (whether the mate's window was up to date in the frame the catch came into its hands)
	var covered_while_held := false
	var over_pond := ""
	var hole_room := false
	var clickable_in_hands := false
	var shown_while_held := true
	var back := false
	for i in range(60 * 30):
		stage._process(1.0 / 60.0)
		var had := session.carrying
		# (Here every frame runs in one frame of the engine's: as if the mate had just been drawn, so
		# that only a redraw asked for after its own frame counts.)
		stage.set("_queued_frame", -1)
		stage.set("_shown", stage.view.picture())
		app._process(1.0 / 60.0)
		if had == null and session.carrying != null and handed_over == "":
			var shown: MatePicture = stage.get("_shown")
			# (To be drawn again this frame, as it is now: with the catch in its hands.)
			handed_over = "up to date" if int(stage.get("_queued_frame")) == Engine.get_process_frames() and shown != null \
					and shown.key == stage.view.picture().key else "a frame late"
		if session.phase == Fishing.Phase.WAITING:
			resting += 1 if stage.activity() == 1 else 0
			if pond_window == null:
				for child in view.get_children():
					if child is Window and (child as Window).get_child(0) is FishingView.PondCanvas:
						ponds += 1
						pond_window = child
				beside = pond_window != null and not Rect2i(pond_window.position, pond_window.size).intersects(stage.screen_rect()) \
						and Rect2(Vector2(pond_window.position), Vector2(pond_window.size)).encloses(session.pond)
		elif session.phase == Fishing.Phase.REELING:
			busy += 1 if stage.activity() == 2 else 0
		var windows: Dictionary = view.get("_catches")
		if session.phase == Fishing.Phase.FETCHING and not app.catches.is_empty() and windows.has(app.catches[0]):
			own_window = own_window or (windows[app.catches[0]] as Window).visible
		if session.carrying != null and session.carrying.picked < 0.0 and windows.has(session.carrying):
			hidden_in_hands = not (windows[session.carrying] as Window).visible and stage.view.picture().lively
			clickable_in_hands = clickable_in_hands or app.catch_at(session.carrying.pos) != null
			if over_pond == "":
				# (Held over the pond for a moment: the pond's window draws it too.)
				var was_at := session.carrying.pos
				session.carrying.pos = session.pond.get_center()
				view.refresh()
				var pond_canvas: Node = null
				for child in view.get_children():
					if child is Window and (child as Window).get_child(0) is FishingView.PondCanvas:
						pond_canvas = (child as Window).get_child(0)
				var in_pond_boxes := (view.call("_pond_drawn", session) as Array).size() > 1
				over_pond = "drawn there" if pond_canvas != null and int(pond_canvas.get("held")) == session.carrying.serial and in_pond_boxes else "hidden"
				session.carrying.pos = was_at
				view.refresh()
				# (On Windows the hole for clicks keeps clear of it, with room for a frame's move.)
				var boxes: Array = stage.call("_held_up_boxes")
				var body := Rect2(session.carrying.pos - Vector2(stage.window.position), Vector2.ZERO)
				for corner in session.carrying.corners_now():
					body = body.expand(corner - Vector2(stage.window.position))
				hole_room = not boxes.is_empty() and (boxes[0] as Rect2).encloses(body.grow(0.04 * stage.brain.height))
				# (The hole the window really uses: clear of it beside it, and none over it.)
				var beside_it: Rect2 = stage.call("_hole_for", body.position - Vector2(10.0, -0.5 * body.size.y), 1.0, false)
				var over_it: Rect2 = stage.call("_hole_for", body.get_center(), 1.0, false)
				hole_room = hole_room and not beside_it.intersects(body) and not over_it.has_area()
			if not covered_while_held:
				covered_while_held = true
				view.set_covered([] as Array[Rect2i])  # (a full-screen game gone from another screen)
				shown_while_held = (windows[session.carrying] as Window).visible
			var held := session.carrying
			var box := Rect2(held.pos - Vector2.ONE * held.reach(), Vector2.ONE * held.reach() * 2.0)
			var drawn_in := Rect2(stage.screen_rect())
			outside = maxf(outside, maxf(maxf(drawn_in.position.x - box.position.x, box.end.x - drawn_in.end.x),
					maxf(drawn_in.position.y - box.position.y, box.end.y - drawn_in.end.y)))
		if session.catches >= 1 and session.phase == Fishing.Phase.WAITING:
			back = true
			break
	_check(resting > 0 and busy > 0, "waiting for a bite counts as resting for the frame rate, reeling in does not")
	_check(ponds == 1 and beside, "the pond has a window of its own, beside the mate's and not over it, holding the whole pond")
	_check(session.catches >= 1 and app.achievements.value("catches") == session.catches
		and app.achievements.value("boots") + app.achievements.value("coins") == session.catches
		and app.achievements.value("fishing_trips") == 1 and app.achievements.is_unlocked("GONE_FISHING"),
		"the trip and what it catches count towards the achievements (%d caught)" % session.catches)
	_check(own_window and hidden_in_hands and covered_while_held and not shown_while_held,
		"a catch lying on the bank has a window of its own, which hides once the buddy has it in its hands (the desktop tour checks that the buddy's window draws it), and stays hidden when a full-screen game comes or goes")
	_check(outside <= 0.0, "and all the while it is in its hands, from the moment it is picked up, it is inside the buddy's window (%.0f px out)" % outside)
	_check(handed_over == "up to date", "the buddy's window is asked to draw it again in the very frame its own window hides (%s)" % handed_over)
	_check(not clickable_in_hands, "in the buddy's hands a catch takes no clicks: they are the buddy's")
	_check(over_pond == "drawn there", "held over the pond, a catch is drawn by the pond's window too, at the same place, so the pond never hides it (%s)" % over_pond)
	_check(hole_room, "and on Windows the hole for clicks keeps clear of a catch in a mate's hands, with room for where it moves next")
	# On Windows the hole round the pointer that lets clicks through a mate's window stops it being
	# drawn there too: it keeps clear of a catch the mate holds up, and there is none over it.
	var held_box := Rect2(100.0, 100.0, 40.0, 40.0)
	var beside_it := MateStage.hole_round(Vector2(90.0, 120.0), 44, [held_box])
	var over_it := MateStage.hole_round(Vector2(120.0, 120.0), 44, [held_box])
	var nothing_held := MateStage.hole_round(Vector2(90.0, 120.0), 44, [])
	_check(beside_it.has_area() and not beside_it.intersects(held_box) and beside_it.has_point(Vector2(90.0, 120.0))
		and not over_it.has_area() and nothing_held.size == Vector2(44.0, 44.0) and nothing_held.intersects(held_box),
		"on Windows, the hole for clicks round the pointer keeps clear of a catch the mate holds up, and there is none over it")
	_check(back and app.catches.is_empty() and (view.get("_catches") as Dictionary).is_empty(),
		"once it has vanished and the buddy is back fishing, nothing of it is left: no catch and no window")
	# A click on a catch lying about, as its window passes it on (the desktop tour clicks one for real).
	var first := FishingCatch.make(FishingCatch.Kind.COIN, Vector2(stage.brain.foot_x - 3.0 * stage.brain.height, stage.brain.floor_y - 15.0),
		Vector2.ZERO, stage.brain.height, stage.brain)
	var kicked := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(stage.brain.foot_x - 4.0 * stage.brain.height, stage.brain.floor_y - 25.0),
		Vector2.ZERO, stage.brain.height, stage.brain)
	app.catches.append(first)
	app.catches.append(kicked)
	for i in range(120):
		app._process(1.0 / 60.0)
	app.click_catch(first, first.pos)
	app.click_catch(kicked, kicked.pos)
	_check(first.picked >= 0.0 and not kicked.asleep and kicked.vel.length() > stage.brain.height,
		"a click on a catch lying about kicks a boot or picks up a coin")
	# A catch lying in front of the mate: a click there is on the catch, whichever window is on top.
	var near := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(stage.brain.foot_x + 0.3 * stage.brain.height, stage.brain.floor_y - 20.0),
		Vector2.ZERO, stage.brain.height, stage.brain)
	near.asleep = true
	app.catches.append(near)
	var pokes := [0]
	stage.brain.happened.connect(func(what: String, _detail: String) -> void:
		if what == "poke":
			pokes[0] += 1)
	# (The pointer's last known place is somewhere else: it is only looked up once a frame, and the
	# click is where the click is.)
	stage.pointer_at = near.pos + Vector2(0.0, -2.0 * stage.brain.height)
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.position = near.pos - Vector2(stage.window.position)
	stage._unhandled_input(press)
	_check(not near.asleep and pokes[0] == 0, "a click on a boot lying in front of the mate kicks the boot, and does not poke the mate")

	app.stop_fishing(stage)
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	_check(app.fishing.is_empty() and stage.view.fishing == null and stage.brain.state != MateBrain.State.FISH and not stage.brain.playing,
		"Stop fishing: the rod goes, the pond dries up, and the mate is itself again")
	_check(_menu_texts(stage).has("Go fishing"), "and the menu offers it again")

	# Switched off on the Settings page, it stops, and what lies about fades away at once; a build
	# without it has no trace of it.
	var lying := app.catches.size()
	app.start_fishing(stage)
	app.settings.fishing = false
	app.apply_settings()
	for i in range(60 * 2):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	_check(lying > 0 and app.fishing.is_empty() and app.catches.is_empty() and not _menu_texts(stage).has("Go fishing")
		and not app.start_fishing(stage), "switched off by the player, it stops, what lay about fades away at once (%d), and it is neither offered nor started" % lying)
	app.settings.fishing = true
	var original := BuddyConfig.current()
	BuddyConfig.use(_build_without(["fishing"]))
	var traces := PackedStringArray()
	if _menu_texts(stage).has("Go fishing") or app.start_fishing(stage):
		traces.append("menu")
	for f in Features.player_switches():
		if f.id == "fishing":
			traces.append("Settings switch")
	var a := _fresh_achievements()
	for d in a.shown():
		if ["GONE_FISHING", "OLD_BOOT", "LUCKY_COIN", "PATIENT_ANGLER"].has(d.id):
			traces.append(d.id)
	BuddyConfig.use(original)
	_check(traces.is_empty(), "a build without fishing has no trace of it: %s" % [traces])
	Fishing.wait_scale = 1.0
	# Every catch fades in the end, and with nothing left the view goes.
	for c in app.catches:
		c.fading = FishingCatch.FADE_SECONDS
	app._process(1.0 / 60.0)
	var gone := app.get_node_or_null("Fishing")
	_check(app.catches.is_empty() and (gone == null or gone.is_queued_for_deletion()), "once nothing lies about, the windows go")
	stage.window.free()
	app.library.close_all()
	app.free()


func _test_fishing_in_a_room() -> void:
	print("Fishing: inside a room")
	var app := _quiet_app()
	app.room = MateRoom.new()
	app.achievements = Achievements.new()
	app.achievements.persist = false
	var window := Window.new()
	var stage := MateStage.new()
	stage.setup(app, window, MateSettings.new("kori"))
	stage._update_world()
	stage.brain.place(150.0, stage.brain.floor_y)
	stage.brain.wake()
	app.stages.append(stage)
	for i in range(10):
		stage._process(1.0 / 60.0)
	Fishing.wait_scale = 0.02
	_check(app.start_fishing(stage), "in a room a mate fishes too")
	var view: FishingView = app.get_node_or_null("Fishing")
	var reeled := false
	for i in range(60 * 20):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		var session := app.fishing_of(stage)
		reeled = reeled or (session != null and session.phase == Fishing.Phase.REELING)
		if not app.catches.is_empty() and (app.catches[0].asleep or app.catches[0].carried):
			break  # (its first catch has come to rest, or the buddy has it already)
	var windows := 0
	for child in view.get_children():
		if child is Window:
			windows += 1
	_check(view.inside and windows == 0 and app.room.get_children().any(func(c: Node) -> bool: return c is FishingView.Layer),
		"the pond and the catches are drawn on a layer of the room, with no windows of their own")
	# (In a room this narrow the buddy fishes with its back to the wall, so what it flicks onto the
	# bank may come to rest against it, or on its head, as well as on the floor.)
	var lowest := -INF
	var first: FishingCatch = app.catches[0] if not app.catches.is_empty() else null
	if first != null:
		for p in first.corners_now():
			lowest = maxf(lowest, p.y)
	_check(reeled and first != null and (first.asleep or first.carried) and first.floor_y == stage.brain.floor_y
		and lowest <= stage.brain.floor_y + 1.0 and first.pos.x >= stage.brain.left_x and first.pos.x <= stage.brain.right_x,
		"it reels in, and what it lands first comes down in the room, on its floor or held up by the buddy, and stays there till the buddy picks it up (%d caught, lowest at %.0f, the floor at %.0f)" % [
			app.catches.size(), lowest, stage.brain.floor_y])
	# A boot lying behind the mate (the layer is drawn under the mates): a tap on the mate's body is
	# the mate's, and one beside it, on the boot, is the boot's.
	var behind := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(stage.brain.foot_x, stage.brain.floor_y - 20.0), Vector2.ZERO,
		stage.brain.height, stage.brain)
	behind.asleep = true
	app.catches.append(behind)
	var taps := [0]
	stage.brain.happened.connect(func(what: String, _detail: String) -> void:
		if what == "poke":
			taps[0] += 1)
	var tap := InputEventMouseButton.new()
	tap.button_index = MOUSE_BUTTON_LEFT
	tap.pressed = true
	tap.position = behind.pos  # (on the boot, and on the mate's legs in front of it)
	var on_both: bool = behind.hit(tap.position) and (stage.call("_body_rect") as Rect2).has_point(tap.position)
	stage._unhandled_input(tap)
	var untap := InputEventMouseButton.new()
	untap.button_index = MOUSE_BUTTON_LEFT
	untap.position = tap.position
	stage._unhandled_input(untap)
	_check(on_both and taps[0] == 1 and behind.asleep, "inside a room, a tap on a mate with a boot lying behind it is the mate's, not the boot's")
	# A coin come to rest against the mate's side, where catches stop, but within reach of a tap on
	# the mate: a tap on the coin picks it up.
	var r := 0.5 * FishingCatch.COIN_SIZE * stage.brain.height
	var beside := FishingCatch.make(FishingCatch.Kind.COIN, Vector2(stage.brain.foot_x + MateCrowd.half_width(stage.brain) + r + 1.0,
		stage.brain.floor_y - r), Vector2.ZERO, stage.brain.height, stage.brain)
	beside.asleep = true
	app.catches.append(beside)
	var on_coin := InputEventMouseButton.new()
	on_coin.button_index = MOUSE_BUTTON_LEFT
	on_coin.pressed = true
	on_coin.position = beside.pos
	var near_body: bool = (stage.call("_body_rect") as Rect2).has_point(on_coin.position)
	stage._unhandled_input(on_coin)
	var off_coin := InputEventMouseButton.new()
	off_coin.button_index = MOUSE_BUTTON_LEFT
	off_coin.position = on_coin.position
	stage._unhandled_input(off_coin)
	_check(near_body and beside.picked >= 0.0 and taps[0] == 1,
		"and a tap on a coin resting against its side picks the coin up, and does not poke the mate")
	# Over a minute's fishing it fetches what it catches, from the bank in front of it (inside a
	# room the pond leaves room for one), and never wades in. (Now and then one slides off the buddy
	# and on out onto the water, out of its reach: that one it leaves lying.)
	var session := app.fishing_of(stage)
	var bank := 0.0  # (between the front of the buddy, where it fishes from, and its pond, in its heights)
	if session != null:
		var front: float = (session.get("_stood") as Vector2).x + session.side * MateCrowd.half_width(stage.brain)
		bank = ((session.pond.position.x if session.side > 0 else session.pond.end.x) - front) * session.side / stage.brain.height
	_check(bank >= 0.4, "inside a room its pond leaves a bank in front of it for its catch to land on (%.2f heights)" % bank)
	var landed: Array[FishingCatch] = []
	var landed_when := []  # (an Array, which the lambda below shares rather than copies)
	var carried := {}
	var waded := false
	var clock_now := [0.0]
	if session != null:
		session.landed.connect(func(c: FishingCatch) -> void:
			landed.append(c)
			landed_when.append(clock_now[0]))
		for i in range(60 * 60):
			stage._process(1.0 / 60.0)
			app._process(1.0 / 60.0)
			clock_now[0] += 1.0 / 60.0
			for c in landed:
				if c.carried:
					carried[c] = true
			var x := stage.brain.foot_x
			waded = waded or (session.rod_down() and x > session.pond.position.x and x < session.pond.end.x)
	var due := 0  # (landed long enough ago to have been fetched)
	var fetched := 0
	var left := PackedStringArray()
	var left_on_land := 0
	for k in range(landed.size()):
		if landed_when[k] <= clock_now[0] - 12.0:
			due += 1
			fetched += 1 if carried.has(landed[k]) else 0
			if not carried.has(landed[k]):
				var x := landed[k].pos.x
				left.append("landed at %.1f s, lying at (%.0f, %.0f), asleep %s" % [landed_when[k], x, landed[k].pos.y, landed[k].asleep])
				left_on_land += 0 if session != null and x > session.pond.position.x and x < session.pond.end.x else 1
	_check(session != null and due >= 3 and fetched >= due - 1 and left_on_land == 0 and not waded,
		"inside a room it fetches what it catches (%d of %d over a minute), from the bank in front of its pond, never wading in; any left lie out on the water %s" % [fetched, due, left])
	Fishing.wait_scale = 1.0
	app.stop_fishing(stage)
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	for c in app.catches:
		c.fading = FishingCatch.FADE_SECONDS
	app._process(1.0 / 60.0)
	stage.free()
	window.free()
	app.room.free()
	app.library.close_all()
	app.free()

## A buddy with something in its hands (Twiga's twig, Lark's lute, Rowan's sword): it puts it away
## before it fishes and takes it out again after, with clips of its own, and walks and stands
## without it in between. The clips are known for what they are, and played once.
func _test_fishing_props() -> void:
	print("Fishing: putting away what it holds")
	var problems := PackedStringArray()
	for key: String in ["fish_stow", "fish_unstow", "fish_walk"]:
		if SpritePackLoader.normalise_key(key + "_10x2")[0] != key:
			problems.append(key)
	var picture := Image.create_empty(40, 60, false, Image.FORMAT_RGBA8)
	picture.fill_rect(Rect2i(10, 10, 20, 50), Color.ORANGE)
	var whole := SCRATCH.path_join("props_whole")
	DirAccess.make_dir_recursive_absolute(whole)
	for key: String in ["idle", "fish_hold", "fish_stow", "fish_unstow", "fish_walk"]:
		picture.save_png(whole.path_join(key + ".png"))
	var made: Variant = SpritePackLoader.load_pack("props_whole", whole)
	var props := made as SpriteCharacter
	if props == null:
		problems.append("the pack: %s" % [made])
	else:
		for key: String in ["fish_stow", "fish_unstow", "fish_walk"]:
			var clip := props.get_clip(key).frames(true) if props.has_clip(key) else null
			if clip == null or clip.loop != (key == "fish_walk"):
				problems.append("%s plays %s" % [key, "once" if clip != null and not clip.loop else "over and over" if clip != null else "not at all"])
		if not props.dance_clips.is_empty():
			problems.append("dances %s" % [props.dance_clips.map(func(d: DanceClip) -> String: return d.id)])
		props.close()
	_check(problems.is_empty(), "fish_stow, fish_unstow and fish_walk are clips for fishing, not dances, and the first two are played once: %s" % [problems])
	var packs := SCRATCH.path_join("props")
	DirAccess.make_dir_recursive_absolute(packs)
	for key: String in ["idle", "fish_hold", "fish_stow", "fish_walk"]:
		picture.save_png(packs.path_join(key + ".png"))
	var report := PackChecker.report_for_folder(packs)
	_check(report.contains("but no fish_unstow") and report.contains("but no fish_reel") == false and not report.contains("but no fish_walk")
		and report.contains("plays once"), "Check characters says which of them a buddy that puts something away is missing")
	var walking_only := SCRATCH.path_join("props_walk")
	DirAccess.make_dir_recursive_absolute(walking_only)
	for key: String in ["idle", "walk", "fish_walk"]:
		picture.save_png(walking_only.path_join(key + ".png"))
	_check(PackChecker.report_for_folder(walking_only).contains("fish_walk clip but no fish_stow"),
		"and that a fish_walk clip with no fish_stow is never shown (nor is it a dance)")

	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var prop := PropStandIn.new()
	prop.coming = {"fish_stow": true}
	var b := _standing_brain(prop, _quiet_settings(), clock, conductor, 600.0)
	b.update(1.0 / 60.0)
	b.face(1)
	Fishing.wait_scale = 0.02
	var f := Fishing.new(b, _seeded(70))
	f.begin(Fishing.plan(b))
	_fish_for(f, 0.5, now)
	var stood_by := b.clip() == "idle" and b.clip_time > 0.4 and not f.holding() and not b.prop_away
	prop.coming.erase("fish_stow")
	_fish_for(f, 2.0 / 60.0, now)
	var stowing := b.clip() == "fish_stow" and not f.holding()
	var took := 0.0
	while b.clip() == "fish_stow" and took < 3.0:
		stowing = stowing and not f.holding()
		_fish_for(f, 1.0 / 60.0, now)
		took += 1.0 / 60.0
	_check(stood_by and stowing, "it puts away what it holds with its fish_stow clip once that can be shown (till then it carries on with its idle clip), the rod not drawn meanwhile")
	_check(absf(took - 1.2) < 0.1 and b.clip() == "fish_hold" and b.prop_away and f.holding(),
		"and once it has (%.2f s, the clip's length), the rod is in its hands" % took)

	# Sent fishing near the end of its idle clip, it finishes it, and puts its thing away from idle's
	# first frame, where fish_stow starts, without a jump; further from the end, it starts at once.
	for left: float in [1.5, 5.0, 7.0]:
		var late := _standing_brain(PropStandIn.new(), _quiet_settings(), clock, conductor, 900.0)
		late.update(1.0 / 60.0)
		late.face(1)
		late.clip_time = PropStandIn.CLIPS["idle"] - left
		var g := Fishing.new(late, _seeded(74))
		g.begin(Fishing.plan(late))
		var waited := 0.0
		var idle_at := 0.0  # (where its idle clip was the frame before fish_stow came)
		for i in range(60 * 7):
			idle_at = fposmod(late.clip_time, PropStandIn.CLIPS["idle"])
			_fish_for(g, 1.0 / 60.0, now)
			if late.clip() == "fish_stow":
				break
			waited += 1.0 / 60.0
		var soon := left <= Fishing.ROUND_WAIT
		var from_first := idle_at < Fishing.ROUND_SLACK or idle_at > PropStandIn.CLIPS["idle"] - 1.0 / 30.0
		_check(late.clip() == "fish_stow" and (absf(waited - left) < 0.1 and from_first if soon else waited < 0.1),
			"sent fishing %.1f s from the end of its idle clip: %s (after %.2f s, idle at %.2f s)" % [left,
				"it finishes it, and puts its thing away from idle's first frame, without a jump" if soon else "it puts its thing away at once", waited, idle_at])

	# It walks to its catch, and back, in fish_walk, and stands in fish_hold meanwhile. (Its catch
	# is put a little way off along the bank, for it to walk to.) Its rod is only ever drawn at the
	# grip of a clip for it, from the frame it takes it up.
	var walked_clips := {}
	var stood_clips := {}
	var caught: Array[FishingCatch] = []
	f.landed.connect(func(one: FishingCatch) -> void: caught.append(one))
	var moved_off := false
	var state_was := -1
	var rod_elsewhere := PackedStringArray()
	for i in range(60 * 20):
		_fish_for(f, 1.0 / 60.0, now, [], caught)
		var settled := b.state == state_was  # (the clip catches up with a new state the frame after)
		state_was = b.state
		if f.holding() and b.clip() != "fish_hold" and b.clip() != "fish_reel" and not rod_elsewhere.has(b.clip()):
			rod_elsewhere.append(b.clip())
		if f.phase == Fishing.Phase.FETCHING and not f.rod_down() and not caught.is_empty() and not moved_off:
			moved_off = true
			caught[0].pos = Vector2(b.foot_x - f.side * 1.6 * b.height, b.floor_y - 0.5 * caught[0].size)
			caught[0].vel = Vector2.ZERO
			caught[0].spin = 0.0
		if f.rod_down() and settled:
			if b.state == MateBrain.State.WALK:
				walked_clips[b.clip()] = true
			elif b.state == MateBrain.State.IDLE or f.phase == Fishing.Phase.PICKING_UP:
				stood_clips[b.clip()] = true
		if f.catches >= 1 and f.phase == Fishing.Phase.WAITING:
			break
	Fishing.wait_scale = 1.0
	_check(moved_off and f.catches >= 1 and walked_clips.keys() == ["fish_walk"] and not stood_clips.has("idle") and b.prop_away,
		"with it put away, it fetches its catch walking in fish_walk and standing in fish_hold: %s, %s" % [walked_clips.keys(), stood_clips.keys()])
	_check(rod_elsewhere.is_empty(), "and its rod is drawn only with the clips that hold it, from the frame it takes it up again: %s" % [rod_elsewhere])

	# Stopped, it takes it out again with fish_unstow (the rod gone at once), then stands as before.
	prop.coming = {"fish_unstow": true}
	f.stop()
	_fish_for(f, 0.3, now)
	var held_on := b.clip() == "fish_hold" and not f.holding() and f.running()
	prop.coming.clear()
	_fish_for(f, 2.0 / 60.0, now)
	var unstowing := b.clip() == "fish_unstow" and not b.prop_away
	var out := 0.0
	while f.running() and out < 3.0:
		_fish_for(f, 1.0 / 60.0, now)
		out += 1.0 / 60.0
	_fish_for(f, 1.0 / 60.0, now)
	_check(held_on and unstowing and absf(out - 1.0) < 0.1 and b.clip() == "idle" and b.state == MateBrain.State.IDLE and b.fish_step == "",
		"stopped, it takes it out again with fish_unstow once that can be shown (%.2f s), the rod gone at once, then stands as before" % out)

	# Stopped before its fish_stow could be shown: it stands as it was, with no rod, and never puts
	# its thing away. Stopped half way through putting it away: it finishes, then takes it out again
	# with fish_unstow. No rod either way.
	for when: String in ["before", "half way through"]:
		var early := PropStandIn.new()
		early.coming = {"fish_stow": true} if when == "before" else {}
		var e := _standing_brain(early, _quiet_settings(), clock, conductor, 600.0)
		e.update(1.0 / 60.0)
		e.face(1)
		var h := Fishing.new(e, _seeded(72))
		h.begin(Fishing.plan(e))
		_fish_for(h, 0.3 if when == "before" else 0.6, now)
		var step_then := e.fish_step
		h.stop()
		var seen := PackedStringArray()
		var rod_frames := 0
		for i in range(60 * 4):
			_fish_for(h, 1.0 / 60.0, now)
			if seen.is_empty() or seen[seen.size() - 1] != e.clip():
				seen.append(e.clip())
			rod_frames += 1 if h.holding() else 0
			if not h.running():
				break
		_fish_for(h, 2.0 / 60.0, now)
		if seen[seen.size() - 1] != e.clip():
			seen.append(e.clip())
		var wanted := ["idle"] if when == "before" else ["fish_stow", "fish_unstow", "idle"]
		_check(Array(seen) == wanted and rod_frames == 0 and not e.prop_away and e.state == MateBrain.State.IDLE and step_then == ("idle" if when == "before" else "stow"),
			"stopped %s putting away what it holds: %s, with no rod (%s)" % [when, "it stands as it was" if when == "before" else "it finishes, then takes it out again", seen])

	# Carried off as it fishes: the rod goes, and it has its thing back at once (it shows it carried).
	var c := _standing_brain(PropStandIn.new(), _quiet_settings(), clock, conductor, 900.0)
	c.update(1.0 / 60.0)
	c.face(1)
	var g := Fishing.new(c, _seeded(71))
	g.begin(Fishing.plan(c))
	_fish_for(g, 2.5, now)
	var was_away := c.prop_away
	c.begin_drag()
	_fish_for(g, 0.2, now)
	var no_unstow := not c.prop_away and c.clip() != "fish_unstow"
	c.end_drag()
	_fish_for(g, 2.0, now)
	_check(was_away and no_unstow and not g.running(), "carried off as it fishes, it has its thing back at once, with no fish_unstow")

	# Changed into another buddy as it takes its thing out again (one with things to put away too):
	# the new one has nothing put away, and stands as itself at once, its idle clip running, with no
	# fish_unstow and no rod.
	var d := _standing_brain(PropStandIn.new(), _quiet_settings(), clock, conductor, 1200.0)
	d.update(1.0 / 60.0)
	d.face(1)
	var k := Fishing.new(d, _seeded(73))
	k.begin(Fishing.plan(d))
	_fish_for(k, 2.5, now)
	var put_away := d.prop_away
	k.stop()
	_fish_for(k, 2.0 / 60.0, now)
	var unstowing_then := d.clip() == "fish_unstow"
	d.set_character(PropStandIn.new())
	var clips_after := PackedStringArray()
	var idle_ran := 0.0
	var rod_after := 0
	for i in range(60 * 2):
		_fish_for(k, 1.0 / 60.0, now)
		if clips_after.is_empty() or clips_after[clips_after.size() - 1] != d.clip():
			clips_after.append(d.clip())
		if k.running() and d.clip() == "idle":
			idle_ran = maxf(idle_ran, d.clip_time)
		rod_after += 1 if k.holding() else 0
		if not k.running():
			break
	_check(put_away and unstowing_then and not clips_after.has("fish_unstow") and not clips_after.has("fish_hold")
		and idle_ran > 0.2 and rod_after == 0 and not k.running() and not d.prop_away,
		"changed into another buddy as it takes its thing out again: it stands as the new one at once, its idle clip running, with no fish_unstow and no rod (%s)" % [clips_after])


## What a buddy does to fetch its catch when things get in the way: a boot kicked further off as it
## goes, or back at it, a coin the player picks up first, a catch too far off or out on its pond, a
## mate in its way there or back, a pat, a treat or a break reminder on the way, being stopped or
## picked up as it goes or with its catch in its hands, and the app taking it for a game. (Each
## catch is put down on the bank behind the buddy, away from its pond, so that it has a walk to
## make: landed ones mostly lie between it and its pond, within its reach. See _just_landed.)
func _test_fishing_fetch() -> void:
	print("Fishing: fetching the catch")
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	Fishing.wait_scale = 0.02

	# A boot kicked further along the bank as it goes for it: it goes after it without stopping,
	# and picks it up where it came to rest. Meanwhile the other mates leave its spot free.
	var one := _just_landed(library, clock, conductor, now, 900.0, 80, FishingCatch.Kind.BOOT, 1.6)
	var b: MateBrain = one[0]
	var f: Fishing = one[1]
	var boot: FishingCatch = one[2]
	var away := -f.side  # (the way to its catch from where it fishes)
	var kicked_from := NAN
	var picked_at := Vector2.INF  # (where it stood, and where the boot lay, as it picked it up)
	var tries := 0
	var spot_kept := true
	var fishing_all_along := true
	for i in range(60 * 12):
		_fish_for(f, 1.0 / 60.0, now, [], [boot] as Array[FishingCatch])
		if f.rod_down() and b.state == MateBrain.State.WALK and is_nan(kicked_from):
			kicked_from = boot.pos.x
			boot.asleep = false
			boot.vel = Vector2(away * 2.5, -2.0) * b.height
		tries = maxi(tries, f.get("_retries"))
		if f.phase == Fishing.Phase.FETCHING and f.rod_down():
			var kept := b.reach()
			spot_kept = spot_kept and kept.x <= 900.0 and kept.y >= 900.0
			fishing_all_along = fishing_all_along and b.is_fishing()
		if f.phase == Fishing.Phase.PICKING_UP and not picked_at.is_finite():
			picked_at = Vector2(b.foot_x, (f.get("_pick_from") as Vector2).x)
		if boot.gone():
			break
	var further := (picked_at.y - kicked_from) * away
	_check(boot.gone() and further > 0.5 * b.height and tries == 0
		and absf(picked_at.y - picked_at.x) <= MateCrowd.half_width(b) + boot.reach() + 0.15 * b.height,
		"a boot kicked further along the bank as it goes for it: it goes after it without stopping, and picks it up where it came to rest (%.0f px further on, %d stops)" % [further, tries])
	_check(spot_kept and fishing_all_along and is_nan(b.keep_free_to) == (f.phase == Fishing.Phase.WAITING),
		"on its way it is still fishing (a pat or a treat finds it so), and the other mates leave its spot free for it to come back to")

	# A boot kicked back at it as it comes up: it waits for it to come down, and picks it up off the
	# floor, not out of the air.
	one = _just_landed(library, clock, conductor, now, 900.0, 86, FishingCatch.Kind.BOOT, 1.6)
	b = one[0]
	f = one[1]
	var flying: FishingCatch = one[2]
	away = -f.side
	var thrown := false
	var lifted_from := INF
	for i in range(60 * 12):
		_fish_for(f, 1.0 / 60.0, now, [], [flying] as Array[FishingCatch])
		if not thrown and f.rod_down() and b.state == MateBrain.State.WALK and absf(b.foot_x - flying.pos.x) < 0.9 * b.height:
			thrown = true
			flying.asleep = false
			flying.vel = Vector2(-away * 1.2, -3.0) * b.height
		if f.phase == Fishing.Phase.PICKING_UP and lifted_from == INF:
			lifted_from = b.floor_y - (f.get("_pick_from") as Vector2).y
		if flying.gone():
			break
	_check(thrown and flying.gone() and lifted_from < 0.25 * b.height,
		"a boot kicked back at it as it comes up: it waits for it to come down, and picks it up off the floor (%.2f heights up)" % (lifted_from / b.height))

	# A drawn buddy (Remix) stopped on its way to its catch packs up as itself: it does not raise its
	# arm for a rod it has not got.
	one = _just_landed(library, clock, conductor, now, 900.0, 89, FishingCatch.Kind.BOOT, 1.6, library.load_character("remix"))
	b = one[0]
	f = one[1]
	var remix_catch: FishingCatch = one[2]
	var walked_for := 0.0
	for i in range(60 * 6):
		_fish_for(f, 1.0 / 60.0, now, [], [remix_catch] as Array[FishingCatch])
		walked_for = walked_for + 1.0 / 60.0 if b.state == MateBrain.State.WALK and f.rod_down() else 0.0
		if walked_for >= 0.5:
			break
	var on_its_way := b.state == MateBrain.State.WALK
	f.stop()
	var highest_arm := -INF
	for i in range(60 * 2):
		_fish_for(f, 1.0 / 60.0, now, [], [remix_catch] as Array[FishingCatch])
		if not f.running():
			break
		highest_arm = maxf(highest_arm, b.limbs.arm_r)
	_check(on_its_way and highest_arm < 40.0 and not f.running(),
		"a drawn buddy stopped on its way to its catch packs up as itself, with no arm raised for a rod it has not got (arm at %.0f degrees at most)" % highest_arm)

	# A coin within its reach that jiggles there and never settles (wedged between a wall and its
	# head, say): it picks it up after a moment, as it is, rather than wait for it to lie still.
	one = _just_landed(library, clock, conductor, now, 900.0, 87, FishingCatch.Kind.COIN, 1.6)
	b = one[0]
	f = one[1]
	var wedged: FishingCatch = one[2]
	var wedged_at := Vector2(b.foot_x - f.side * (MateCrowd.half_width(b) + 0.5 * wedged.size), b.floor_y - 0.9 * b.height)
	var waited := 0.0
	for i in range(60 * 12):
		wedged.pos = wedged_at + Vector2(0.0, 1.5 * sin(i * 1.3))  # (jiggling, never at rest)
		wedged.vel = Vector2(0.0, 90.0 * cos(i * 1.3))
		wedged.asleep = false
		_fish_for(f, 1.0 / 60.0, now, [], [wedged] as Array[FishingCatch])
		if f.phase == Fishing.Phase.PICKING_UP or not f.running() or f.phase == Fishing.Phase.RETURNING:
			break
		waited += 1.0 / 60.0
	_check(f.phase == Fishing.Phase.PICKING_UP and waited < Fishing.STILL_SECONDS + 0.5,
		"a coin within its reach that jiggles there and never settles (wedged between a wall and its head, say): it picks it up after a moment (%.1f s)" % waited)

	# A coin the player picks up before it gets there: it turns back at once, goes back to its spot
	# and fishes on.
	one = _just_landed(library, clock, conductor, now, 900.0, 81, FishingCatch.Kind.COIN, 1.6)
	b = one[0]
	f = one[1]
	var coin: FishingCatch = one[2]
	away = -f.side
	var picked := false
	var held_it := false
	var picked_x := NAN
	var went_on := 0.0  # (how much further it went once the coin was picked up)
	for i in range(60 * 12):
		_fish_for(f, 1.0 / 60.0, now, [], [coin] as Array[FishingCatch])
		if picked:
			went_on = maxf(went_on, (b.foot_x - picked_x) * away)
		elif f.rod_down() and b.state == MateBrain.State.WALK:
			picked = coin.click(coin.pos)
			picked_x = b.foot_x
		held_it = held_it or f.carrying != null
		if picked and f.phase == Fishing.Phase.WAITING:
			break
	_check(picked and not held_it and went_on <= 0.05 * b.height and f.phase == Fishing.Phase.WAITING
		and absf(b.foot_x - 900.0) <= 0.05 * b.height,
		"a coin the player picks up before it gets there: it turns back at once (%.1f px on), goes back to its spot and fishes on" % went_on)

	# One further from where it fishes than it goes: it leaves it lying there, and fishes on.
	one = _just_landed(library, clock, conductor, now, 900.0, 82, FishingCatch.Kind.BOOT, Fishing.FETCH_FURTHEST + 1.0)
	b = one[0]
	f = one[1]
	var far: FishingCatch = one[2]
	var left_spot := false
	for i in range(60 * 6):
		_fish_for(f, 1.0 / 60.0, now, [], [far] as Array[FishingCatch])
		left_spot = left_spot or absf(b.foot_x - 900.0) > 0.05 * b.height
		if f.phase == Fishing.Phase.WAITING:
			break
	_check(not left_spot and f.phase == Fishing.Phase.WAITING and not far.carried and not far.gone()
		and far.pos.x > b.left_x and far.pos.x < b.right_x, "one further off than it goes (on its screen) it leaves lying there, and fishes on")

	# One out on its pond: it goes as far as the bank, never into the water, and picks it up from
	# there if it can reach it; one further out it leaves lying, and it goes back and fishes on.
	for how: String in ["near the bank", "further out"]:
		one = _just_landed(library, clock, conductor, now, 900.0, 87, FishingCatch.Kind.BOOT, 1.6)
		b = one[0]
		f = one[1]
		var wet: FishingCatch = one[2]
		var near_edge := f.pond.position.x if f.side > 0 else f.pond.end.x
		wet.pos.x = near_edge + f.side * (0.12 if how == "near the bank" else 0.7) * f.pond.size.x
		var deepest := -INF  # (how far the buddy's body ever went over the pond)
		var got := false
		for i in range(60 * 12):
			_fish_for(f, 1.0 / 60.0, now, [], [wet] as Array[FishingCatch])
			deepest = maxf(deepest, (b.foot_x + f.side * MateCrowd.half_width(b) - near_edge) * f.side)
			got = got or f.carrying == wet
			if f.phase == Fishing.Phase.WAITING and f.get("_caught") == null:
				break
		var wanted := how == "near the bank"
		_check(got == wanted and deepest <= 1.0 and f.phase == Fishing.Phase.WAITING and absf(b.foot_x - 900.0) <= 0.05 * b.height,
			"a catch on its pond %s: it %s from the bank, never wading in (%.0f px over), and fishes on" % [how, "picks it up" if wanted else "leaves it lying, out of its reach", deepest])

	# A mate in its way (asleep there): it bumps into it, stops, and tries again a moment later, a
	# couple of times, facing its catch all the while; then it goes back and fishes on, rather than
	# walk into it for ever.
	one = _just_landed(library, clock, conductor, now, 900.0, 83, FishingCatch.Kind.BOOT, 2.2)
	b = one[0]
	f = one[1]
	var beyond: FishingCatch = one[2]
	away = -f.side
	var in_the_way := _fisher(library, "remix", clock, conductor, 900.0 + away * 1.1 * b.height)
	in_the_way.sleep(60.0)
	var crowd: Array[MateBrain] = [b, in_the_way]
	var settled := false
	var set_offs := 0
	var walking_there := false
	var stopped_at := NAN
	var shortest_wait := INF
	var turned_away := 0
	for i in range(60 * 20):
		now[0] += 1.0 / 60.0
		for m in crowd:
			m.update(1.0 / 60.0)
		MateCrowd.step(crowd, 1.0 / 60.0)
		f.update(1.0 / 60.0, crowd)
		FishingCatch.step([beyond] as Array[FishingCatch], crowd, 1.0 / 60.0)
		var going := f.phase == Fishing.Phase.FETCHING and b.state == MateBrain.State.WALK and b.walking_direction() == away
		if going and not walking_there:
			set_offs += 1
			if not is_nan(stopped_at):
				shortest_wait = minf(shortest_wait, now[0] - stopped_at)
		elif walking_there and not going:
			stopped_at = now[0]
		walking_there = going
		if f.phase == Fishing.Phase.FETCHING and set_offs >= 1 and not going and b.facing != away:
			turned_away += 1  # (waiting to try again, it faces its catch)
		if f.phase == Fishing.Phase.WAITING:
			settled = true
			break
	_check(settled and set_offs == 1 + Fishing.MOST_RETRIES and shortest_wait >= Fishing.RETRY_PAUSE - 0.05
		and turned_away == 0 and not beyond.gone() and absf(b.foot_x - 900.0) <= 0.05 * b.height,
		"a mate asleep in its way: it stops, tries again a moment later (%d tries, %.2f s apart), facing its catch, then goes back and fishes on" % [set_offs, shortest_wait])

	# A mate put down on its spot while it is away: it waits for the way back to clear, facing its
	# spot, rather than walk into the mate again and again or give up fishing; once the mate has
	# gone, it goes back and fishes on.
	one = _just_landed(library, clock, conductor, now, 900.0, 88, FishingCatch.Kind.BOOT, 1.6)
	b = one[0]
	f = one[1]
	var fetched: FishingCatch = one[2]
	away = -f.side
	var on_its_spot: MateBrain = null
	var packed_up := false
	var back_at := NAN
	var walks_into := 0  # (times it sets off towards the mate while it is still there)
	var was_walking := false
	crowd = [b]
	for i in range(60 * 20):
		now[0] += 1.0 / 60.0
		for m in crowd:
			m.update(1.0 / 60.0)
		MateCrowd.step(crowd, 1.0 / 60.0)
		f.update(1.0 / 60.0, crowd)
		FishingCatch.step([fetched] as Array[FishingCatch], crowd, 1.0 / 60.0)
		if on_its_spot == null and f.phase == Fishing.Phase.CHEERING and f.carrying != null:
			on_its_spot = _fisher(library, "remix", clock, conductor, 900.0 - away * 0.2 * b.height)
			on_its_spot.sleep(60.0)
			crowd.append(on_its_spot)
			back_at = now[0] + 6.0
		var walking := b.state == MateBrain.State.WALK
		if walking and not was_walking and crowd.size() > 1 and f.phase == Fishing.Phase.RETURNING:
			walks_into += 1
		was_walking = walking
		if on_its_spot != null and now[0] >= back_at and crowd.size() > 1:
			crowd.erase(on_its_spot)  # (it is taken away again)
		packed_up = packed_up or f.phase == Fishing.Phase.PACKING_UP
		if f.phase == Fishing.Phase.WAITING and on_its_spot != null:
			break
	_check(on_its_spot != null and not packed_up and f.phase == Fishing.Phase.WAITING and absf(b.foot_x - 900.0) <= 0.08 * b.height
		and walks_into == 0,
		"a mate put down on its spot while it is away: it waits for the way back to clear, without walking into it (%d times), then goes back and fishes on" % walks_into)

	# Its catch beyond another buddy's pond: it does not wade across that one either. It is turned
	# back at its edge, as any mate walking that way is, and in the end goes back and fishes on.
	var other_fisher := _fisher(library, "remix", clock, conductor, 450.0)
	other_fisher.face(1)
	var other_fishing := Fishing.new(other_fisher, _seeded(92))
	other_fishing.begin(Fishing.plan(other_fisher))
	for i in range(60 * 3):
		_fish_for(other_fishing, 1.0 / 60.0, now)
	other_fishing.set("_wait", 1.0e6)  # (no bite for it meanwhile)
	one = _just_landed(library, clock, conductor, now, 1000.0, 93, FishingCatch.Kind.BOOT, 1.0)
	b = one[0]
	f = one[1]
	var past_it: FishingCatch = one[2]
	past_it.pos.x = other_fishing.pond.position.x - 0.3 * b.height  # (on the far side of the other pond)
	crowd = [b, other_fisher]
	var crossed := false
	var gave_up := false
	for i in range(60 * 20):
		now[0] += 1.0 / 60.0
		for m in crowd:
			m.update(1.0 / 60.0)
		MateCrowd.step(crowd, 1.0 / 60.0)
		f.update(1.0 / 60.0, crowd)
		other_fishing.update(1.0 / 60.0, crowd)
		FishingCatch.step([past_it] as Array[FishingCatch], crowd, 1.0 / 60.0)
		crossed = crossed or (b.foot_x > other_fishing.pond.position.x and b.foot_x < other_fishing.pond.end.x)
		if f.phase == Fishing.Phase.WAITING:
			gave_up = true
			break
	_check(other_fishing.side == 1 and f.side == 1 and not crossed and gave_up and not past_it.gone() and other_fishing.running(),
		"its catch beyond another buddy's pond: it is turned back at that pond's edge too, and goes back and fishes on")
	other_fishing.stop()

	# A pat, a treat or a break reminder on its way to its catch: hearts and a hop, no treat (its
	# catch comes first), and on it goes for its catch, still fishing.
	one = _just_landed(library, clock, conductor, now, 900.0, 89, FishingCatch.Kind.BOOT, 2.0)
	b = one[0]
	f = one[1]
	var still_wanted: FishingCatch = one[2]
	var petted := false
	var fed := true
	for i in range(60 * 12):
		_fish_for(f, 1.0 / 60.0, now, [], [still_wanted] as Array[FishingCatch])
		if f.rod_down() and b.state == MateBrain.State.WALK and not petted:
			petted = b.pet(true)
			fed = b.feed()
			b.remind(MateBrain.ACT_DANCE)
		if still_wanted.gone():
			break
	_check(petted and not fed and still_wanted.gone() and f.running() and f.catches == 1,
		"a pat, a treat or a break reminder on its way to its catch: hearts and a hop, no treat, and on it goes for its catch")

	# Stopped from the menu on its way to its catch: it stops where it is, with no rod in its hands,
	# and its catch lies where it was.
	one = _just_landed(library, clock, conductor, now, 900.0, 90, FishingCatch.Kind.BOOT, 2.4)
	b = one[0]
	f = one[1]
	var not_fetched: FishingCatch = one[2]
	for i in range(60 * 6):
		_fish_for(f, 1.0 / 60.0, now, [], [not_fetched] as Array[FishingCatch])
		if f.rod_down() and b.state == MateBrain.State.WALK and absf(b.foot_x - 900.0) > 0.3 * b.height:
			break
	var stopped_x := b.foot_x
	f.stop()
	var rod_shown := 0
	var idling := 0.0  # (how far into its idle clip it got as it packed up: it stands as itself)
	for i in range(60 * 3):
		_fish_for(f, 1.0 / 60.0, now, [], [not_fetched] as Array[FishingCatch])
		rod_shown += 1 if f.holding() else 0
		if f.running() and b.clip() == "idle":
			idling = maxf(idling, b.clip_time)
	_check(absf(b.foot_x - stopped_x) < 0.05 * b.height and rod_shown == 0 and idling > 0.3 and not f.running() and not not_fetched.carried
		and not not_fetched.gone() and b.state == MateBrain.State.IDLE,
		"stopped on its way to its catch, it stops where it is and stands as itself, with no rod in its hands, and the catch lies where it was (%.0f px on)" % (b.foot_x - stopped_x))

	# Picked up as it goes for it: it stops fishing, and its catch lies where it was.
	one = _just_landed(library, clock, conductor, now, 900.0, 84, FishingCatch.Kind.BOOT, 1.6)
	b = one[0]
	f = one[1]
	var left_lying: FishingCatch = one[2]
	for i in range(60 * 6):
		_fish_for(f, 1.0 / 60.0, now, [], [left_lying] as Array[FishingCatch])
		if f.rod_down() and b.state == MateBrain.State.WALK:
			break
	b.begin_drag()
	_fish_for(f, 1.0, now, [], [left_lying] as Array[FishingCatch])
	b.end_drag()
	_fish_for(f, 2.0, now, [], [left_lying] as Array[FishingCatch])
	_check(not f.running() and not left_lying.carried and not left_lying.gone(),
		"picked up as it goes for its catch, it stops fishing, and the catch lies where it was")

	# Bending down to its catch, it holds it up hanging from its hands, below its face. Stopped then
	# (from the menu), it straightens up smoothly, with no rod in its hands, and the catch vanishes;
	# picked up with its catch in its hands, or dropped by the app (for a game), the catch vanishes.
	for how: String in ["stopped", "picked up", "dropped"]:
		one = _just_landed(library, clock, conductor, now, 900.0, 85, FishingCatch.Kind.COIN, 1.6)
		b = one[0]
		f = one[1]
		var in_hands: FishingCatch = one[2]
		away = -f.side
		var most_lean := 0.0
		var below_hands := true
		var cheered := false
		for i in range(60 * 10):
			_fish_for(f, 1.0 / 60.0, now, [], [in_hands] as Array[FishingCatch])
			if f.phase == Fishing.Phase.PICKING_UP:
				most_lean = maxf(most_lean, b.body.lean * away)
				if how == "stopped" and f.get("_t") >= 0.4 * Fishing.PICK_SECONDS:
					break
			if f.phase == Fishing.Phase.CHEERING and f.carrying != null:
				below_hands = below_hands and in_hands.pos.y > f.hands().y and in_hands.pos.distance_to(f.held_at()) < 1.0
				cheered = cheered or float(b.get("_poke_t")) < 0.9
				if f.get("_t") >= 0.3:
					break
		var holding_it := f.carrying == in_hands and in_hands.carried
		if how == "stopped":
			var bent := b.stoop
			f.stop()
			# (At once, not by the safety net a second later: see FishingCatch's _held_ago.)
			var let_go_now := not in_hands.carried and in_hands.picked >= 0.0
			var held_there := in_hands.pos
			var rose_now := 0.0
			var biggest_step := 0.0
			var was := bent
			var rod_shown_now := 0
			for i in range(60):
				_fish_for(f, 1.0 / 60.0, now, [], [in_hands] as Array[FishingCatch])
				biggest_step = maxf(biggest_step, absf(b.stoop - was))
				was = b.stoop
				rod_shown_now += 1 if f.holding() else 0
				if not in_hands.gone():
					rose_now = maxf(rose_now, held_there.y - in_hands.pos.y)
			_check(holding_it and let_go_now and rose_now < 1.0,
				"stopped from the menu with its catch in its hands, it lets go of it at once, and it vanishes in its own window, where it was (%.1f px up)" % rose_now)
			_check(bent > 0.5 and biggest_step < 0.15 and b.stoop == 0.0 and rod_shown_now == 0,
				"stopped as it bends down to its catch, it straightens up smoothly (by %.2f a frame at most), with no rod in its hands" % biggest_step)
		elif how == "picked up":
			_check(most_lean >= 15.0 and below_hands and cheered,
				"to pick its catch up it bends down towards it (leaning %.0f degrees), and holds it up hanging from its hands; a coin makes it cheer" % most_lean)
			b.begin_drag()
		else:
			f.drop()
			b.stop_fishing()
		var let_go_at := in_hands.pos
		_fish_for(f, 0.1, now, [], [in_hands] as Array[FishingCatch])
		var where_left := "in its own window" if not in_hands.carried and in_hands.picked >= 0.0 else "in its hands" if in_hands.picked >= 0.0 else "not vanishing"
		var rose := 0.0
		for i in range(30):
			_fish_for(f, 1.0 / 60.0, now, [], [in_hands] as Array[FishingCatch])
			if not in_hands.gone():
				rose = maxf(rose, let_go_at.y - in_hands.pos.y)
		_check(where_left == "in its own window" and rose < 1.0,
			"%s with its catch in its hands, it lets go of it, and it vanishes in its own window, where it was (%s, %.1f px up)" % [how, where_left, rose])
		_fish_for(f, 0.9, now, [], [in_hands] as Array[FishingCatch])
		if how == "picked up":
			b.end_drag()
		_check(holding_it and in_hands.gone() and f.carrying == null and not f.running() and not b.is_fishing(),
			"%s with its catch in its hands, the catch vanishes" % how)

	# A buddy with no clips for fishing (one a player made) holds its catch up in front of it, a little
	# under half its height up.
	var plain := SlowClipStandIn.new()
	plain.ready = true
	one = _just_landed(library, clock, conductor, now, 900.0, 94, FishingCatch.Kind.BOOT, 1.2, plain)
	b = one[0]
	f = one[1]
	var plainly_held: FishingCatch = one[2]
	var up := NAN
	var ahead := NAN
	for i in range(60 * 10):
		_fish_for(f, 1.0 / 60.0, now, [], [plainly_held] as Array[FishingCatch])
		if f.phase == Fishing.Phase.CHEERING and f.carrying != null and f.get("_t") > 0.3:
			up = (b.foot_y - plainly_held.pos.y) / b.height
			ahead = (plainly_held.pos.x - b.foot_x) * b.facing / b.height
			break
	_check(up > 0.25 and up < 0.5 and ahead > 0.15 and ahead < 0.45,
		"a buddy with no clips for fishing holds its catch up in front of it, a little under half its height up (%.2f up, %.2f ahead, in its heights)" % [up, ahead])

	# A boot lying on its side is turned upright as it is lifted, never through the floor.
	one = _just_landed(library, clock, conductor, now, 900.0, 91, FishingCatch.Kind.BOOT, 1.6)
	b = one[0]
	f = one[1]
	var on_its_side: FishingCatch = one[2]
	on_its_side.angle = 2.17  # (turned well over, and facing the other way: as some come to rest)
	on_its_side.flip = true
	on_its_side.pos.y = 0.0
	var lowest_then := -INF
	for corner in on_its_side.corners_now():
		lowest_then = maxf(lowest_then, corner.y)
	on_its_side.pos.y = b.floor_y - lowest_then  # (resting on the floor)
	var below_floor := -INF
	var lifted := false
	for i in range(60 * 10):
		_fish_for(f, 1.0 / 60.0, now, [], [on_its_side] as Array[FishingCatch])
		if f.phase == Fishing.Phase.PICKING_UP:
			lifted = true
			for corner in on_its_side.corners_now():
				below_floor = maxf(below_floor, corner.y - on_its_side.floor_y)
		if f.phase == Fishing.Phase.CHEERING:
			break
	_check(lifted and below_floor <= 0.5, "a boot lying turned over turns upright as it is lifted, never through the floor (%.1f px below it at most)" % below_floor)

	# A catch left carried with nobody holding it (its buddy gone some other way) vanishes too.
	var orphan := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(300.0, 800.0), Vector2.ZERO, 150.0, b)
	orphan.carry()
	var orphans: Array[FishingCatch] = [orphan]
	var let_go_of := false
	for i in range(60 * 3):
		FishingCatch.step(orphans, [], 1.0 / 60.0)
		let_go_of = let_go_of or (not orphan.carried and orphan.picked >= 0.0)
	_check(orphans.is_empty() and let_go_of, "and one carried with nobody holding it any more is let go of, and vanishes by itself in its own window")
	Fishing.wait_scale = 1.0
	library.close_all()


## The buddies that put away what they hold to fish (Twiga's twig, Lark's lute, Rowan's sword):
## each has all three clips for it, played as the app expects them, and the frames where one of
## them meets idle or fish_hold look alike, so that nothing jumps as the app goes from one to the
## next. Then each of them in a session: it puts its thing away before the rod is drawn, and takes
## it out again once it stops.
func _test_put_away_clips() -> void:
	print("Fishing: Twiga, Lark and Rowan put things away")
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var putting_away := PackedStringArray()
	var problems := PackedStringArray()
	var odd_ones := PackedStringArray()
	for info in library.available():
		var character := library.load_character(info.id)
		if not character is SpriteCharacter or not character.has_clip(MateBrain.FISH_STOW_CLIP):
			continue
		putting_away.append(info.id)
		var buddy := character as SpriteCharacter
		buddy.load_now(true)
		var clips := {}
		for key: String in ["idle", "walk", MateBrain.FISH_STOW_CLIP, MateBrain.FISH_UNSTOW_CLIP, MateBrain.FISH_WALK_CLIP, MateBrain.FISH_HOLD_CLIP]:
			clips[key] = buddy.get_clip(key).frames(true) if buddy.has_clip(key) else null
			if clips[key] == null:
				problems.append("%s has no %s" % [info.id, key])
		if clips.values().has(null):
			continue
		var idle: SpriteClip = clips["idle"]
		var hold: SpriteClip = clips[MateBrain.FISH_HOLD_CLIP]
		var stow: SpriteClip = clips[MateBrain.FISH_STOW_CLIP]
		var unstow: SpriteClip = clips[MateBrain.FISH_UNSTOW_CLIP]
		var walk: SpriteClip = clips["walk"]
		var fish_walk: SpriteClip = clips[MateBrain.FISH_WALK_CLIP]
		for key: String in [MateBrain.FISH_STOW_CLIP, MateBrain.FISH_UNSTOW_CLIP]:
			var once: SpriteClip = clips[key]
			if once.loop or once.has_grip() or once.duration() < 0.8 or once.duration() > 2.0:
				problems.append("%s: %s loops %s, grip %s, %.2f s" % [info.id, key, once.loop, once.has_grip(), once.duration()])
		if not fish_walk.loop or absf(fish_walk.duration() - walk.duration()) > 0.001 or fish_walk.frame_count() != walk.frame_count() \
				or not is_equal_approx(fish_walk.scale, walk.scale):
			problems.append("%s: fish_walk is not in step with walk" % info.id)
		var last_stow := stow.frame_count() - 1
		var last_unstow := unstow.frame_count() - 1
		for meeting: Array in [["idle into fish_stow", idle, 0, stow, 0], ["fish_stow into fish_hold", stow, last_stow, hold, 0],
				["fish_hold into fish_unstow", hold, 0, unstow, 0], ["fish_unstow into idle", unstow, last_unstow, idle, 0]]:
			var a: SpriteClip = meeting[1]
			var b: SpriteClip = meeting[3]
			var differ := _frames_differ(a, meeting[2], b, meeting[4])
			# (Frames of clips drawn at different sizes are resized to be lined up, which blurs edges.)
			var most := Vector2(2.0, 6.0) if is_equal_approx(a.scale, b.scale) else Vector2(12.0, 18.0)
			if differ.x > most.x or differ.y > most.y:
				problems.append("%s: %s differ by %.1f in coverage and %.1f in colour (of 255)" % [info.id, meeting[0], differ.x, differ.y])
		# (The check can tell them apart: with the thing put away, fish_hold is not the picture.)
		var apart := _frames_differ(idle, 0, hold, 0)
		if apart.x < 20.0:
			odd_ones.append("%s (%.1f)" % [info.id, apart.x])
	putting_away.sort()
	_check(putting_away == PackedStringArray(["lark", "rowan", "twiga"]) and problems.is_empty() and odd_ones.is_empty(),
		"Twiga, Lark and Rowan put away what they hold to fish: fish_stow and fish_unstow played once, fish_walk in step with walk, and where those meet idle and fish_hold the frames look alike: %s %s %s" % [putting_away, problems, odd_ones])

	# Each of them fishing: what it holds is put away (fish_stow) before the rod is drawn, and taken
	# out (fish_unstow) once it stops, before it stands as in its picture again.
	var wrong := PackedStringArray()
	for id in putting_away:
		var b := _fisher(library, id, clock, conductor, 600.0)
		var f := Fishing.new(b, _seeded(5))
		f.begin(Fishing.plan(b))
		var shown := PackedStringArray()
		var rod_too_soon := false
		for i in range(60 * 8):
			_fish_for(f, 1.0 / 60.0, now)
			if shown.is_empty() or shown[shown.size() - 1] != b.clip():
				shown.append(b.clip())
			rod_too_soon = rod_too_soon or (f.holding() and not b.prop_away)
			if f.phase == Fishing.Phase.WAITING:
				break
		var put_away := b.prop_away and f.phase == Fishing.Phase.WAITING
		f.stop()
		for i in range(60 * 5):
			_fish_for(f, 1.0 / 60.0, now)
			if shown[shown.size() - 1] != b.clip():
				shown.append(b.clip())
			if not f.running():
				break
		for i in range(3):
			_fish_for(f, 1.0 / 60.0, now)
		if shown[shown.size() - 1] != b.clip():
			shown.append(b.clip())
		var stow_at := shown.find(MateBrain.FISH_STOW_CLIP)
		var unstow_at := shown.find(MateBrain.FISH_UNSTOW_CLIP)
		if not put_away or rod_too_soon or stow_at < 0 or shown.find(MateBrain.FISH_HOLD_CLIP, stow_at) < 0 or unstow_at < stow_at \
				or shown[shown.size() - 1] != "idle" or b.prop_away or f.running():
			wrong.append("%s: %s, put away %s, rod too soon %s" % [id, shown, put_away, rod_too_soon])
	_check(putting_away.size() == 3 and wrong.is_empty(),
		"and each of them puts it away before its rod is drawn, and takes it out again when it stops: %s" % [wrong])
	library.close_all()


# Draws frame [param i] of [param clip] as the app does, [param unit] times smaller than the idle
# clip's pixels (each clip at its own scale), its anchor at [param origin], on a see-through
# picture of [param size].
func _drawn_frame(clip: SpriteClip, i: int, unit: float, origin: Vector2, size: Vector2i) -> Image:
	var image: Image = ((clip.get("_images") as Array)[i] as Image).duplicate()
	image.convert(Image.FORMAT_RGBA8)
	var k := clip.scale / unit
	var scaled := Vector2i((Vector2(image.get_size()) * k).round())
	if scaled != image.get_size():
		image.resize(scaled.x, scaled.y, Image.INTERPOLATE_BILINEAR)
	var canvas := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	var at := Vector2i((origin - Vector2(clip.anchor_x, clip.anchor_y) * k).round())
	canvas.blit_rect(image, Rect2i(Vector2i.ZERO, image.get_size()), at)
	return canvas


# How different frame [param ai] of [param a] and frame [param bi] of [param b] look as the app
# draws them, lined up by their anchors, each at its own scale (and both at the coarser one's size,
# so that neither is enlarged): the mean difference in coverage, and in colour (premultiplied), from
# 0 to 255, over the pixels either covers.
func _frames_differ(a: SpriteClip, ai: int, b: SpriteClip, bi: int) -> Vector2:
	var unit := maxf(a.scale, b.scale)
	var size := Vector2i(2, 2) * maxi(maxi(a.frame_size.x, a.frame_size.y), maxi(b.frame_size.x, b.frame_size.y))
	var origin := Vector2(size) * Vector2(0.5, 0.75)
	var pa := _drawn_frame(a, ai, unit, origin, size)
	var pb := _drawn_frame(b, bi, unit, origin, size)
	var used := pa.get_used_rect().merge(pb.get_used_rect())
	var da := pa.get_region(used).get_data()
	var db := pb.get_region(used).get_data()
	var coverage := 0.0
	var colour := 0.0
	var count := 0
	for k in range(0, da.size(), 4):
		var aa := da[k + 3]
		var ab := db[k + 3]
		if aa == 0 and ab == 0:
			continue
		count += 1
		coverage += absi(aa - ab)
		for c in range(3):
			colour += absf(da[k + c] * aa - db[k + c] * ab) / 765.0
	return Vector2(coverage, colour) / maxf(count, 1.0)


# A buddy (Kori, or [param buddy]) fishing at [param x] that has just landed a catch, swapped for
# one of [param kind] lying still on the bank [param along] of its heights from it, on the side away
# from its pond: [its brain, its fishing, the catch].
func _just_landed(library: CharacterLibrary, clock: BeatClock, conductor: Conductor, now: Array, x: float, seed: int,
		kind: FishingCatch.Kind, along: float, buddy: CharacterBase = null) -> Array:
	var b := _fisher(library, "kori", clock, conductor, x) if buddy == null \
			else _standing_brain(buddy, _quiet_settings(), clock, conductor, x)
	b.update(1.0 / 60.0)
	b.face(1)
	var f := Fishing.new(b, _seeded(seed))
	var landed: Array[FishingCatch] = []
	f.landed.connect(func(c: FishingCatch) -> void: landed.append(c))
	f.begin(Fishing.plan(b))
	for i in range(60 * 30):
		_fish_for(f, 1.0 / 60.0, now, [], landed)
		if f.phase == Fishing.Phase.FETCHING:
			break
	var mine := FishingCatch.make(kind, Vector2.ZERO, Vector2.ZERO, b.height, b, _seeded(seed + 1000))
	mine.pos = Vector2(x - f.side * along * b.height, b.floor_y - (0.5 if kind == FishingCatch.Kind.COIN else 0.3) * mine.size)
	mine.asleep = true
	f.set("_caught", mine)
	f.set("_kind", kind)
	return [b, f, mine]


## Fishing among other mates, and in a world that changes: a second buddy fishing, mates walking or
## carried into a fisher, a game's players, a walk to the pond cut short, the screen or the buddy
## changing under it, gravity off, a mate going over to another, and a pond stopped as it comes.
func _test_fishing_with_others() -> void:
	print("Fishing: with other mates, and the world changing")
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var library := CharacterLibrary.new()
	library.scan()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]

	# A second buddy fishes clear of the first and its pond, wherever it starts from.
	var first := _fisher(library, "kori", clock, conductor, 600.0)
	first.face(1)
	var one := Fishing.new(first, _seeded(11))
	one.begin(Fishing.plan(first))
	_fish_for(one, 1.0, now)
	var clashes := PackedStringArray()
	for x: float in [300.0, 700.0, 900.0, 1100.0, 1400.0]:
		for facing: int in [1, -1]:
			var second := _fisher(library, "kori", clock, conductor, x)
			second.face(facing)
			var taken: Array[Vector2] = [one.span()]
			var two := Fishing.new(second, _seeded(12))
			if not two.begin(Fishing.plan(second, false, taken), taken):
				clashes.append("from %d: no room" % x)
				continue
			var mine := two.span()
			if mine.y > taken[0].x and mine.x < taken[0].y:
				clashes.append("from %d facing %d: %s over %s" % [x, facing, mine, taken[0]])
	_check(clashes.is_empty(), "a second buddy fishes clear of the first and its pond, wherever it starts from: %s" % [clashes])
	var cramped := _fisher(library, "kori", clock, conductor, 1100.0)
	cramped.right_x = 1200.0
	var most_taken: Array[Vector2] = [Vector2(cramped.left_x, 1000.0)]
	_check(Fishing.plan(cramped, false, most_taken).is_empty(), "and with no room left beside it, it has nowhere to fish")

	# It stands its ground: a mate walking into its back turns round, and one carried right across it
	# does not move it, let alone into its own pond.
	var walker := _fisher(library, "remix", clock, conductor, 250.0)
	walker.walk_to(1000.0)
	var carried := _fisher(library, "kori", clock, conductor, 350.0)
	carried.begin_drag()
	var crowd: Array[MateBrain] = [first, walker, carried]
	var stood := first.foot_x
	var furthest := 0.0
	for i in range(60 * 3):
		now[0] += 1.0 / 60.0
		carried.drag_to(lerpf(350.0, 950.0, i / 180.0), first.foot_y - 40.0)
		for b in crowd:
			b.update(1.0 / 60.0)
		MateCrowd.step(crowd, 1.0 / 60.0)
		one.update(1.0 / 60.0, crowd)
		furthest = maxf(furthest, absf(first.foot_x - stood))
	carried.end_drag()
	_check(furthest < 1.0 and one.running() and one.phase != Fishing.Phase.PACKING_UP and walker.foot_x < stood,
		"a fisher stands its ground: a mate walking into its back turns round, and one carried across it does not move it (%.1f)" % furthest)

	# A game's players go where the game sends them, across a pond and on past the buddy fishing,
	# as players pass each other (or the game would be held up), and the buddy fishes on where it
	# stood.
	var player := _fisher(library, "remix", clock, conductor, 1400.0)
	player.playing = true
	player.walk_to(200.0)
	var crossed := false
	var with_player: Array[MateBrain] = [first, player]
	for i in range(60 * 14):
		now[0] += 1.0 / 60.0
		for b in with_player:
			b.update(1.0 / 60.0)
		MateCrowd.step(with_player, 1.0 / 60.0)
		one.update(1.0 / 60.0, with_player)
		crossed = crossed or player.foot_x < one.pond.position.x
	var past_it := player.foot_x < first.foot_x - MateCrowd.half_width(first) - MateCrowd.half_width(player)
	_check(crossed and past_it and absf(first.foot_x - stood) < 1.0 and one.running(),
		"a mate a game walks about goes across a pond and on past the buddy fishing, which fishes on where it stood (got to %d)" % player.foot_x)
	player.playing = false

	# A buddy on its way to fish beyond another (with no room this side of it) goes past it in the
	# same way, rather than bump into its back, turn round and give up for want of room.
	var lead := _fisher(library, "kori", clock, conductor, 400.0)
	lead.face(1)
	var leading := Fishing.new(lead, _seeded(13))
	leading.begin(Fishing.plan(lead))
	var beyond := _fisher(library, "kori", clock, conductor, 150.0)
	beyond.face(1)
	var past: Array[Vector2] = [leading.span()]
	var spot := Fishing.plan(beyond, false, past)
	var further := Fishing.new(beyond, _seeded(18))
	var heard: Array = []
	further.happened.connect(func(what: String, _detail: String) -> void: heard.append(what))
	var walked := further.begin(spot, past) and further.phase == Fishing.Phase.WALKING
	var lead_at := lead.foot_x
	var two_fishing: Array[MateBrain] = [lead, beyond]
	for i in range(60 * 18):
		now[0] += 1.0 / 60.0
		for b in two_fishing:
			b.update(1.0 / 60.0)
		MateCrowd.step(two_fishing, 1.0 / 60.0)
		leading.update(1.0 / 60.0, two_fishing)
		further.update(1.0 / 60.0, two_fishing)
	_check(walked and float(spot.get("x", 0.0)) > leading.pond.end.x and absf(beyond.foot_x - float(spot.get("x", 0.0))) < 1.0
		and further.phase > Fishing.Phase.SETTING_UP and further.phase < Fishing.Phase.PACKING_UP and not heard.has("no_room")
		and absf(lead.foot_x - lead_at) < 1.0 and leading.running(),
		"a buddy on its way to fish beyond another walks on past it and fishes where it meant to (%s, at %d of %d)" % [
			heard, beyond.foot_x, float(spot.get("x", 0.0))])
	further.stop()
	leading.stop()
	_fish_for(further, 1.0, now, [lead])
	_fish_for(leading, 1.0, now)

	# Mates walking high up (gravity off) do not turn round over a pond on the floor below, and a
	# buddy standing in mid-air does not fish: there is nowhere for a pond.
	var floating := _quiet_settings()
	floating.gravity = false
	var high := _standing_brain(library.load_character("remix"), floating, clock, conductor, 1400.0)
	high.place(1400.0, 450.0)
	high.walk_to(200.0)
	var over := false
	for i in range(60 * 8):
		_fish_for(one, 1.0 / 60.0, now, [high])
		over = over or high.foot_x < one.pond.position.x
	var up := _standing_brain(library.load_character("kori"), floating, clock, conductor, 800.0)
	up.place(800.0, 450.0)
	up.update(1.0 / 60.0)
	_check(over and up.on_floor() and not Fishing.stands_on_floor(up) and not Fishing.new(up).begin(Fishing.plan(up)),
		"with gravity off, a mate walking high up goes over a pond below, and one standing in mid-air does not fish")
	one.stop()
	_fish_for(one, 1.0, now)

	# Pushed off its spot all the same, or its world changing under it, it packs up.
	var kept := PackedStringArray()
	var changes := {
		"pushed off its spot": func(b: MateBrain) -> void: b.place(b.foot_x - 0.2 * b.height, b.floor_y),
		"its screen's edge": func(b: MateBrain) -> void: b.right_x -= 300.0,
		"its size": func(b: MateBrain) -> void: b.height *= 1.5,
		"its character": func(b: MateBrain) -> void: b.set_character(library.load_character("twiga")),
	}
	var held_by_another := false
	for what: String in changes.keys():
		var b := _fisher(library, "kori", clock, conductor, 600.0)
		b.face(1)
		var s := Fishing.new(b, _seeded(13))
		s.begin(Fishing.plan(b))
		_fish_for(s, 1.5, now)
		(changes[what] as Callable).call(b)
		_fish_for(s, 0.1, now)
		if s.running() and s.phase != Fishing.Phase.PACKING_UP:
			kept.append(what)
		if what == "its character":
			held_by_another = s.holding()
		_fish_for(s, 1.0, now)
	_check(kept.is_empty(), "pushed off its spot, or its screen's edges, its size or its character changing, it packs up: %s" % [kept])
	_check(not held_by_another, "and changed into another buddy, it holds no rod as its pond dries up (none propped on a stick meanwhile)")

	# Its walk to a pond cut short (another mate in the way), it looks again from where it stands;
	# and if there is no room left, it says so.
	var mover := _fisher(library, "kori", clock, conductor, 230.0)
	mover.right_x = 540.0
	mover.place(230.0, 900.0)
	var trip := Fishing.new(mover, _seeded(14))
	trip.begin(Fishing.plan(mover))
	var was_walking := trip.phase == Fishing.Phase.WALKING
	mover.walk_blocked(mover.walking_direction())
	_fish_for(trip, 8.0, now)
	_check(was_walking and trip.running() and mover.state == MateBrain.State.FISH,
		"its walk to a pond cut short, it looks again from where it stands, and fishes")
	trip.stop()
	_fish_for(trip, 1.0, now)
	var stuck := _fisher(library, "kori", clock, conductor, 230.0)
	stuck.right_x = 540.0
	stuck.place(230.0, 900.0)
	var tries := Fishing.new(stuck, _seeded(15))
	var told: Array = []
	tries.happened.connect(func(what: String, _detail: String) -> void: told.append(what))
	tries.begin(Fishing.plan(stuck))
	var everything: Array[Vector2] = [Vector2(stuck.left_x, stuck.right_x)]
	tries.set("_taken", everything)  # (meanwhile another buddy has begun fishing over all the room there was)
	stuck.walk_blocked(stuck.walking_direction())
	_fish_for(tries, 8.0, now)
	_check(told.has("no_room") and not tries.running() and not stuck.playing,
		"and if there is no room left from where it stands, it gives up, and says so")

	# A mate going over to another, turned back on its way, does not head straight back.
	var visitor := _fisher(library, "remix", clock, conductor, 300.0)
	var friend := _fisher(library, "kori", clock, conductor, 1300.0)
	visitor.call("_visit", friend)
	_run([visitor, friend], 0.5, now)
	var on_its_way := visitor.state == MateBrain.State.WALK and visitor.walking_direction() == 1
	var blocked_at := visitor.foot_x
	visitor.walk_blocked(1)
	_run([visitor, friend], 1.0, now)
	_check(on_its_way and visitor.foot_x <= blocked_at + 1.0,
		"a mate going over to another, turned back on its way, does not head straight back (%.0f px on)" % (visitor.foot_x - blocked_at))

	# Stopped while its pond is still coming, the pond dries up from as big as it got.
	var hasty := _fisher(library, "kori", clock, conductor, 600.0)
	hasty.face(1)
	var quick := Fishing.new(hasty, _seeded(17))
	quick.begin(Fishing.plan(hasty))
	_fish_for(quick, 0.2, now)
	var grew := quick.grown
	quick.stop()
	var biggest := 0.0
	for i in range(30):
		_fish_for(quick, 1.0 / 60.0, now)
		biggest = maxf(biggest, quick.grown)
	_check(grew < 1.0 and biggest <= grew + 0.001,
		"stopped while its pond is still coming, the pond dries up from as big as it got (%.2f, then at most %.2f)" % [grew, biggest])
	library.close_all()


## Fishing in the app, with more going on: --fish and --fish-soon from the command line, the notes
## of a catch, a break reminder and an achievement, a fishing mate's menu during a game of hide and
## seek, a full-screen game, and Always on top.
func _test_fishing_app_more() -> void:
	print("Fishing: in the app, with more going on")
	# --fish: every mate drops in from above as the app starts; this one goes fishing once it has
	# landed. With --fish-soon, what it catches counts towards no achievement.
	var app := _quiet_app()
	app.options = CommandLine.parse(PackedStringArray(["--fish-soon"]))
	app.achievements = _fresh_achievements()
	app.meet_ups = MeetUps.new(app.clock, app.conductor)
	var window := Window.new()
	var stage := TwoScreenStage.new()
	window.add_child(stage)
	stage.setup(app, window, MateSettings.new("kori"))
	stage.place_on_screen(0.3)
	app.stages.append(stage)
	app.start_as_asked()
	var falling := stage.brain.state == MateBrain.State.FALL and app.fishing.is_empty()
	for i in range(60 * 3):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	_check(falling and app.fishing_of(stage) != null, "--fish: the mate drops in as the app starts, and goes fishing once it has landed")
	for i in range(60 * 20):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		if not app.catches.is_empty():
			break
	_check(not app.catches.is_empty() and app.achievements.value("catches") == 0 and app.achievements.value("fishing_trips") == 0,
		"--fish-soon: bites come soon, and neither the trip nor what is caught counts towards an achievement")
	app.stop_fishing(stage)
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	for c in app.catches:
		c.fading = FishingCatch.FADE_SECONDS
	app._process(1.0 / 60.0)
	Fishing.wait_scale = 1.0
	window.free()
	app.library.close_all()
	app.free()

	# --fish: the first bite takes the longest wait, so that a measurement of a buddy waiting for a
	# bite never takes in a reel-in (tools/perf/measure_cpu.py).
	app = _quiet_app()
	app.options = CommandLine.parse(PackedStringArray(["--fish"]))
	app.achievements = _fresh_achievements()
	app.meet_ups = MeetUps.new(app.clock, app.conductor)
	window = Window.new()
	stage = TwoScreenStage.new()
	window.add_child(stage)
	stage.setup(app, window, MateSettings.new("kori"))
	stage.place_on_screen(0.3)
	app.stages.append(stage)
	app.start_as_asked()
	for i in range(60 * 6):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	var waiting := app.fishing_of(stage)
	_check(waiting != null and waiting.phase == Fishing.Phase.WAITING and Fishing.wait_scale == 1.0
		and is_equal_approx(float(waiting.get("_wait")), Fishing.WAIT.y) and waiting.first_wait < 0.0,
		"--fish: its first bite takes the longest wait, a minute; the waits after it are picked at random")
	app.stop_fishing(stage)
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	window.free()
	app.library.close_all()
	app.free()

	# The notes above the fisher: Gone Fishing as its pond comes; then what it caught, unless an
	# achievement it unlocked has something to say (that is shown instead); and never in place of a
	# break reminder.
	app = _quiet_app()
	app.achievements = _fresh_achievements()
	app.achievements.unlocked.connect(app._on_achievement_unlocked)  # (as the app does as it starts)
	app.meet_ups = MeetUps.new(app.clock, app.conductor)
	stage = _stage_on_two_screens(app, 600.0)
	app.stages.append(stage)
	var told := func(id: String) -> bool:
		return stage.view.get("_note_title") == Labels.text("app.achievement_unlocked") \
			and stage.view.get("_note_text") == _achievement_name(app.achievements, id)
	Fishing.wait_scale = 0.02
	app.start_fishing(stage)
	var gone_fishing := false
	for i in range(60 * 3):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		gone_fishing = gone_fishing or told.call("GONE_FISHING")
	_check(app.achievements.value("fishing_trips") == 1 and app.achievements.value("catches") == 0 and gone_fishing,
		"its pond come, Gone Fishing is told above the fisher")
	for i in range(60 * 12):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		if not app.catches.is_empty():
			break
	var first_kind := "LUCKY_COIN" if not app.catches.is_empty() and app.catches[0].kind == FishingCatch.Kind.COIN else "OLD_BOOT"
	_check(not app.catches.is_empty() and app.achievements.is_unlocked(first_kind) and told.call(first_kind),
		"the first catch's achievement is told above the fisher (%s)" % stage.view.get("_note_text"))
	stage.remind_break("Break", "Stand up and stretch!", MateBrain.ACT_HOP, 20.0)
	var fisher_session := app.fishing_of(stage)
	var had := fisher_session.catches
	for i in range(60 * 20):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		if fisher_session.catches > had:
			break
	_check(fisher_session.catches > had and stage.reminding() and stage.view.get("_note_title") == "Break",
		"a catch during a break reminder leaves the reminder showing")

	# Two achievements unlocked by one catch (the tenth, and the first coin) are told one after the
	# other, rather than the second in place of the first.
	var both := _quiet_app()
	both.achievements = _fresh_achievements()
	both.achievements.unlocked.connect(both._on_achievement_unlocked)
	var both_stage := _stage_on_two_screens(both, 600.0)
	both.stages.append(both_stage)
	both.achievements.add("catches", 9)
	both.achievements.add("boots", 9)
	both._on_fish_event("catch", "coin", Fishing.new(both_stage.brain))
	var first_told := str(both_stage.view.get("_note_text"))
	both_stage.view._process(6.0)
	both_stage._process(1.0 / 30.0)
	var then_told := str(both_stage.view.get("_note_text"))
	_check(both.achievements.is_unlocked("PATIENT_ANGLER") and both.achievements.is_unlocked("LUCKY_COIN")
		and first_told == _achievement_name(both.achievements, "PATIENT_ANGLER") and then_told == _achievement_name(both.achievements, "LUCKY_COIN")
		and both_stage.view.announcing(), "two achievements one catch unlocks are told one after the other: %s, then %s" % [first_told, then_told])
	both_stage.character.close()
	both_stage.window.free()
	both.library.close_all()
	both.free()

	# A game of hide and seek between others: the fishing mate's menu still has Stop fishing.
	var other := _stage_on_two_screens(app, 2600.0)
	app.stages.append(other)
	var game_on := app.start_hide_and_seek(other)
	var texts := _menu_texts(stage)
	_check(game_on and app.fishing_of(stage) != null and texts.has("Stop fishing") and texts.has("Stop hide and seek"),
		"during a game of hide and seek between others, a fishing mate's menu still has Stop fishing")
	app.stop_hide_and_seek()

	# A full-screen game on its screen hides what lies about there, as it hides the mates; and the
	# windows follow Always on top. (Two catches the buddy does not fetch, lying well away from it.)
	for k in range(2):
		var lying_about := FishingCatch.make(FishingCatch.Kind.BOOT if k == 0 else FishingCatch.Kind.COIN,
			Vector2(stage.brain.foot_x - (3.0 + k) * stage.brain.height, stage.brain.floor_y - 25.0), Vector2.ZERO,
			stage.brain.height, stage.brain)
		lying_about.asleep = true
		app.catches.append(lying_about)
	for i in range(3):
		app._process(1.0 / 60.0)
	var view: FishingView = app.get_node_or_null("Fishing")
	var catch_windows: Array[Window] = []
	for child in view.get_children():
		if child is Window and (child as Window).get_child(0) is FishingView.CatchCanvas and not child.is_queued_for_deletion():
			catch_windows.append(child)
	app.settings.pause_for_fullscreen = true
	app.fullscreen = FullscreenWatch.new()
	app.fullscreen.covered = [Rect2i(0, 0, 1920, 1080)]
	var mates := app.stages.duplicate()
	app.stages.clear()  # (the mates' own windows are left out: hiding those needs the scene tree)
	app._apply_fullscreen()
	var hidden_all := not catch_windows.is_empty() and catch_windows.all(func(w: Window) -> bool: return not w.visible)
	app.fullscreen.covered = []
	app._apply_fullscreen()
	app.stages.assign(mates)
	_check(hidden_all and catch_windows.all(func(w: Window) -> bool: return w.visible),
		"a full-screen game on its screen hides the boots and coins lying there, until it is gone")
	app.settings.always_on_top = false
	app.apply_settings()
	var below := catch_windows.all(func(w: Window) -> bool: return not w.always_on_top)
	app.settings.always_on_top = true
	app.apply_settings()
	_check(below and catch_windows.all(func(w: Window) -> bool: return w.always_on_top), "and they follow Always on top")
	app.fullscreen.free()
	app.fullscreen = null
	Fishing.wait_scale = 1.0
	app.stop_fishing(stage)
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	for c in app.catches:
		c.fading = FishingCatch.FADE_SECONDS
	app._process(1.0 / 60.0)
	other.window.free()
	stage.window.free()
	app.library.close_all()
	app.free()

## How fishing is shown, and what it costs: the rod hidden while its clip is read, the pond's
## window keeping up with the rod as the buddy hops, framing the pond alone once the rod is put
## away, few drawings while it waits, the pictures drawn smoothly, the windows going when the
## fishing is called off, and on Windows the hole the clicks go through.
func _test_fishing_shown() -> void:
	print("Fishing: how it is shown")
	# The pictures are drawn with their mipmaps in every window, whatever its own filter.
	var pond := FishingArt.pond_texture()
	var coin := FishingArt.coin_frame(0.0)
	_check(pond is CanvasTexture and (pond as CanvasTexture).texture_filter == CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		and coin is CanvasTexture and (coin as CanvasTexture).texture_filter == CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS,
		"the pond, the boot and the coin are drawn smoothly, with their mipmaps, in every window")

	# While its holding clip is still being read, the rod is not drawn (it would be propped on a
	# stick, then jump into its hand).
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var slow := SlowClipStandIn.new()
	var waiting := _standing_brain(slow, _quiet_settings(), clock, conductor, 600.0)
	waiting.update(1.0 / 60.0)
	waiting.face(1)
	var setting_up := Fishing.new(waiting, _seeded(60))
	setting_up.begin(Fishing.plan(waiting))
	_fish_for(setting_up, 0.5, now)
	var hidden_while_read := setting_up.phase == Fishing.Phase.SETTING_UP and not setting_up.holding()
	slow.ready = true
	_fish_for(setting_up, 0.1, now)
	_check(hidden_while_read and setting_up.holding(), "while its holding clip is still being read, the rod is not drawn; once it is, it is")
	setting_up.stop()
	_fish_for(setting_up, 1.0, now)

	# In the app: the pond's window, the rod and the frame rate.
	var app := _quiet_app()
	app.achievements = Achievements.new()
	app.achievements.persist = false
	app.meet_ups = MeetUps.new(app.clock, app.conductor)
	var stage := _stage_on_two_screens(app, 600.0)
	app.stages.append(stage)
	Fishing.wait_scale = 1.0
	# (Its holding clip read first, so the rod is in its hand, not propped on a stick.)
	var reading_until := Time.get_ticks_msec() + 10000
	while stage.character.readiness(MateBrain.FISH_HOLD_CLIP) == CharacterBase.Readiness.COMING and Time.get_ticks_msec() < reading_until:
		OS.delay_msec(10)
	app.start_fishing(stage)
	var session := app.fishing_of(stage)
	for i in range(60 * 3):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	var view: FishingView = app._fishing_view
	var pond_window: Window = null
	for child in view.get_children():
		if child is Window and (child as Window).get_child(0) is FishingView.PondCanvas:
			pond_window = child
	var canvas: FishingView.PondCanvas = pond_window.get_child(0)

	# While it waits, the buddy's own window is drawn again for the rod only when something has moved.
	for i in range(60 * 6):
		if session.phase == Fishing.Phase.WAITING:
			break
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	var rod_changes := 0
	var was := session.rod_serial
	for i in range(60 * 5):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		if session.rod_serial != was and float(session.get("_nibble_t")) < 0.0:
			rod_changes += 1
		was = session.rod_serial
	_check(session.phase == Fishing.Phase.WAITING and rod_changes < 5 * Fishing.WAITING_FPS,
		"while it waits for a bite (but for a nibble), the rod is drawn again only when it has moved: %d times in 5 s, not %d" % [rod_changes, 5 * Fishing.WAITING_FPS])

	# A hop as it waits (a click): the pond's window, which draws the outer part of the rod, keeps up
	# with the buddy's own, frame by frame.
	var looks := {}
	stage.brain.poke()
	var behind := 0
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		var look: PackedInt32Array = view.call("_rod_look", session)
		looks[look] = true
		if canvas.rod != look:
			behind += 1
	_check(looks.size() > 5 and behind == 0 and session.running(),
		"as it hops, the rod in the pond's window keeps up with it every frame (%d places, behind %d of 60)" % [looks.size(), behind])

	# Picked up, the rod goes, and the pond's window stays round the pond as it dries up, however the
	# buddy is carried about.
	stage.brain.begin_drag()
	var frames := {}
	for i in range(30):
		stage.brain.drag_to(stage.brain.foot_x + 12.0, stage.brain.foot_y - 6.0)
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		if pond_window != null and is_instance_valid(pond_window) and session.running():
			frames[Rect2i(pond_window.position, pond_window.size)] = true
	stage.brain.end_drag()
	_check(frames.size() == 1, "picked up as it fishes, the pond's window stays round the pond as it dries up (%d places)" % frames.size())
	for i in range(60 * 2):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)

	# Called away with nothing lying about (here, to play hide and seek), its windows go.
	app.start_fishing(stage)
	for i in range(60 * 2):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	var had_view := app._fishing_view != null
	app.start_hide_and_seek(stage)
	for i in range(10):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	_check(had_view and app.catches.is_empty() and app._fishing_view == null,
		"called away to play hide and seek, with nothing lying about, its pond's window goes at once")
	app.stop_hide_and_seek()

	# A catch's window keeps one size wherever the catch goes (resizing a window costs far more than
	# moving it).
	var flying := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(700.0, 300.0), Vector2.ZERO, stage.brain.height, stage.brain)
	var low_frame := FishingView.catch_frame(flying)
	flying.pos = Vector2(760.0, stage.brain.floor_y - 30.0)
	_check(FishingView.catch_frame(flying).size == low_frame.size, "a catch's window keeps one size, high in the air or on the floor")
	var picked_up := FishingCatch.make(FishingCatch.Kind.COIN, Vector2(700.0, 300.0), Vector2.ZERO, stage.brain.height, stage.brain)
	var sparkles := 1.17 * picked_up.size  # (as far out as FishingArt draws them)
	_check(Rect2(FishingView.catch_frame(picked_up)).encloses(Rect2(picked_up.pos - Vector2.ONE * sparkles, Vector2.ONE * 2.0 * sparkles)),
		"and a coin's window has room for the sparkles as it is picked up")

	# On Windows (where a window's clickable part is all that is drawn of it): a hole round the
	# pointer where nothing is drawn, none over what is, and none once the pointer has gone. A hole
	# beside what is drawn is cut back clear of it, and the pointer stays in it.
	var hole_view := FishingView.new()
	hole_view.app = app
	var w := Window.new()
	w.position = Vector2i(100, 100)
	w.size = Vector2i(300, 300)
	var drawn: Array[Rect2] = [Rect2(150.0, 150.0, 100.0, 100.0), Rect2(300.0, 140.0, 40.0, 20.0)]
	var holes := []
	var bites := []
	for at: Vector2i in [Vector2i(120, 120), Vector2i(180, 180), Vector2i(900, 900), Vector2i(146, 200), Vector2i(270, 152),
			Vector2i(253, 253)]:
		MateStage._pointer_at = at
		MateStage._pointer_frame = Engine.get_process_frames()
		MateStage._pointer_msec = Time.get_ticks_msec()
		hole_view.call("_let_clicks_through", w, func() -> Array[Rect2]: return drawn)
		var polygon := w.mouse_passthrough_polygon
		holes.append(not polygon.is_empty())
		if polygon.size() == 11:
			var hole := Rect2(polygon[5] + Vector2(w.position), polygon[7] - polygon[5])
			bites.append(drawn.any(func(box: Rect2) -> bool: return hole.intersects(box)) or not hole.has_point(Vector2(at)))
	_check(holes == [true, false, false, true, true, true] and not bites.has(true),
		"on Windows, a hole for clicks round the pointer where nothing is drawn, none over what is, none once it has gone, and none that bites into what is drawn beside it: %s, %s" % [holes, bites])
	w.free()
	hole_view.free()
	MateStage._pointer_frame = -1
	# What is drawn of a catch, for that: snug round it, and its shadow on the floor.
	var lying := FishingCatch.make(FishingCatch.Kind.BOOT, Vector2(800.0, stage.brain.floor_y - 25.0), Vector2.ZERO, stage.brain.height, stage.brain)
	var parts := FishingView.catch_drawn(lying)
	var corners_in := true
	for corner in lying.corners_now():
		corners_in = corners_in and parts[0].has_point(corner)
	_check(corners_in and parts[0].get_area() < 0.8 * 4.0 * lying.reach() * lying.reach() and parts.size() == 2
		and parts[1].has_point(Vector2(lying.pos.x, lying.floor_y)), "and what is drawn of a boot is boxed snugly, its shadow too")

	app.stop_fishing(stage)
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	for c in app.catches:
		c.fading = FishingCatch.FADE_SECONDS
	app._process(1.0 / 60.0)
	stage.window.free()
	app.library.close_all()
	app.free()


## Fishing in a hat, on the desktop. A hat makes the mate's window wider (see
## MateStage._apply_layout), and the pond keeps clear of the window it has: the rod and the line are
## drawn whole, every part of them in the mate's window or in the pond's. The "!" at a bite sits
## above the hat. A hat put on as it fishes, or on its way to fish, never leaves its pond under its
## window.
func _test_fishing_in_a_hat() -> void:
	print("Fishing: in a hat")
	var app := _quiet_app()
	app.meet_ups = MeetUps.new(app.clock, app.conductor)
	var stage := _stage_on_two_screens(app, 960.0)
	app.stages.append(stage)
	var kori := stage.character as SpriteCharacter
	kori.load_now(true)  # (its fishing clips read, so that its rod is in its hand from the start)
	Fishing.wait_scale = 0.02
	var b := stage.brain
	var h := b.height
	var bare := maxf(0.85, 0.5 * (clampf(kori.aspect_ratio, 0.3, 2.5) + 1.0)) + 0.06  # (as it always was)

	# Kori fishes with no hat, in a cowboy hat (a wide brim) and in a party hat (a tall one), each way
	# round, through the cast, the wait, the bite, reeling in and landing its catch, to fetching it
	# and casting again. (Each trip with the same wait, catch and throw every time.)
	var cut := PackedStringArray()
	var placed := PackedStringArray()
	var alerts := PackedStringArray()
	var banks := PackedStringArray()
	var trips := 0
	var least_seen := 1000000  # (the fewest frames of a trip in which the rod and both windows were there to look at)
	for hat: String in ["", "cowboy", "party"]:
		for side: int in [1, -1]:
			var look := "%s facing %s" % [hat if hat != "" else "no hat", "right" if side > 0 else "left"]
			stage.set_hat(hat)
			b.place(960.0, b.floor_y)
			b.wake()
			for i in range(10):
				stage._process(1.0 / 60.0)
				app._process(1.0 / 60.0)
			b.face(side)  # (turned just before it plans: standing about, it faces as its pose says)
			if not app.start_fishing(stage):
				placed.append("%s: did not go fishing" % look)
				continue
			var session := app.fishing_of(stage)
			session.set("_rng", _seeded(40 + trips))
			trips += 1
			# Its pond: as far off as it always was with no hat; with one, further off, clear of the
			# window it has.
			var gap := float(session.get("_gap"))
			if session.side != side or (hat == "" and gap != bare) or (hat != "" and gap <= bare) \
					or Rect2(stage.screen_rect()).intersects(session.pond):
				placed.append("%s: %.3f heights off (%.3f with no hat), window %s, pond %s" % [look, gap, bare, stage.screen_rect(), session.pond])
			var worst := {}
			var seen := 0
			var told := false
			var lay := Vector2.INF
			var back := false
			for i in range(60 * 30):
				stage._process(1.0 / 60.0)
				app._process(1.0 / 60.0)
				if session.holding():
					var out := _rod_outside(app, stage, session)
					seen += 1 if out >= 0.0 else 0
					var phase: String = Fishing.Phase.keys()[session.phase]
					if out > 0.0:
						worst[phase] = maxf(out, float(worst.get(phase, 0.0)))
				if session.alert > 0.0 and not told and hat != "":
					# (The "!" as FishingArt.draw_alert draws it: a bubble 0.22 heights tall, with its
					# bottom middle at alert_point, against the hat as it is drawn in this frame.)
					told = true
					var at := stage.view.alert_point()
					var hat_box := _drawn_hat_box(stage.view)
					if hat_box.size.y <= 0.0 or at.y > hat_box.position.y or at.y - 2.0 * maxf(8.0, 0.11 * h) < 0.0:
						alerts.append("%s: \"!\" from %.0f up to %.0f, hat from %.0f" % [look, at.y, at.y - 2.0 * maxf(8.0, 0.11 * h), hat_box.position.y])
				if session.carrying != null and lay == Vector2.INF:
					lay = session.get("_pick_from")
				if session.catches >= 1 and session.phase == Fishing.Phase.WAITING:
					back = absf(b.foot_x - (session.get("_stood") as Vector2).x) <= 0.05 * h
					break
			least_seen = mini(least_seen, seen)
			if not worst.is_empty():
				cut.append("%s: %s" % [look, worst])
			if hat != "":
				if not told:
					alerts.append("%s: no bite" % look)
				# (Its catch, flicked out of the water towards it, lay on the bank, where it went to get it.)
				var near := session.pond.position.x if session.side > 0 else session.pond.end.x
				if lay == Vector2.INF or (near - lay.x) * session.side <= 0.0 or not back:
					banks.append("%s: picked up at %s, pond from %.0f, back at its spot %s" % [look, lay, near, back])
			app.stop_fishing(stage)
			for i in range(60):
				stage._process(1.0 / 60.0)
				app._process(1.0 / 60.0)
			for c in app.catches:
				c.fading = FishingCatch.FADE_SECONDS
			app._process(1.0 / 60.0)
	_check(trips == 6 and placed.is_empty(),
		"with no hat its pond is as far off as ever (%.3f heights); in a cowboy hat or a party hat it is further off, clear of the wider window, either way round: %s" % [bare, placed])
	_check(trips == 6 and least_seen >= 300 and cut.is_empty(),
		"with no hat, in a cowboy hat or in a party hat, either way round, every point of the rod and the line is drawn in the mate's window or the pond's, from the cast to the next (%d frames or more each time): %s" % [least_seen, cut])
	_check(alerts.is_empty(), "the \"!\" at a bite sits above the hat, inside the mate's window: %s" % [alerts])
	_check(banks.is_empty(), "in a hat, its catch lands on the bank, out of the water, and it fetches it from there and goes back to its spot: %s" % [banks])

	# The wider gap must fit beside it too: near the screen's edge, where a pond as far off as with no
	# hat would fit in front of it, one clear of the party hat's window does not, and it fishes the
	# other way.
	stage.set_hat("")
	var edge_x := b.right_x - (Fishing.pond_gap(b) + Fishing.POND_WIDTH + Fishing.POND_MARGIN + 0.1) * h
	b.place(edge_x, b.floor_y)
	b.face(1)
	var bare_plan := Fishing.plan(b)
	stage.set_hat("party")
	var party_plan := Fishing.plan(b)
	var party_room := b.side_room  # (how far its window reaches out to its sides in the party hat)
	_check(bare_plan.get("side") == 1 and party_plan.get("side") == -1 and is_equal_approx(float(party_plan.get("x", 0.0)), edge_x)
		and float(party_plan.get("gap", 0.0)) == Fishing.pond_gap(b) and Fishing.pond_gap(b) > bare,
		"near the screen's edge, a pond that would fit in front of it with no hat does not in a party hat, and it fishes the other way (%s, %s)" % [bare_plan, party_plan])
	# And another buddy fishing beside it keeps clear of all it takes up, its wider gap included,
	# wherever it starts from, in a hat or not.
	b.place(960.0, b.floor_y)
	b.wake()
	for i in range(10):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	b.face(1)
	app.start_fishing(stage)
	var first := app.fishing_of(stage)
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	var taken := first.span()
	var clashes := PackedStringArray()
	if taken.x > b.foot_x - MateCrowd.half_width(b) or taken.y < first.pond.end.x:
		clashes.append("its own %s leaves out its back or its pond %s" % [taken, first.pond])
	for room: float in [0.0, b.side_room]:
		for x: float in [300.0, 700.0, 1300.0, 1700.0]:
			for facing: int in [1, -1]:
				var other := _fisher(app.library, "kori", app.clock, app.conductor, x)
				other.left_x = b.left_x
				other.right_x = b.right_x
				other.side_room = room
				other.face(facing)
				var spans: Array[Vector2] = [taken]
				var trip := Fishing.new(other, _seeded(60))
				if not trip.begin(Fishing.plan(other, false, spans), spans):
					clashes.append("from %d: no room" % x)
					continue
				var mine := trip.span()
				if mine.y > taken.x and mine.x < taken.y:
					clashes.append("from %d facing %d, %.2f to its sides: %s over %s" % [x, facing, room, mine, taken])
				trip.drop()
				other.stop_fishing()
	_check(clashes.is_empty(), "another buddy fishing beside one in a party hat keeps clear of all it takes up, its wider gap included, from wherever it starts: %s" % [clashes])
	app.stop_fishing(stage)
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)

	# A hat put on as it fishes: its window grows, and its pond, where it lies, would be under it. It
	# packs up at once, as when its size changes, standing as itself with its rod put away (wound in,
	# the rod would reach past its window for a moment, where nothing draws it), and nothing of the
	# rod or the line is ever drawn outside the two windows. Sent fishing again, its pond keeps clear
	# of its window. A hat taken off as it fishes leaves it fishing.
	stage.set_hat("")
	b.place(960.0, b.floor_y)
	b.wake()
	for i in range(10):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	b.face(1)
	app.start_fishing(stage)
	var waiting := app.fishing_of(stage)
	for i in range(60 * 3):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		if waiting.phase == Fishing.Phase.WAITING:
			break
	var was_waiting := waiting.phase == Fishing.Phase.WAITING
	stage.set_hat("bobble")
	var packed_in := -1
	var rod_shown := false
	var out_of_both := 0.0
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
		if packed_in < 0 and (waiting.phase == Fishing.Phase.PACKING_UP or not waiting.running()):
			packed_in = i + 1
		if waiting.running() and waiting.holding():
			rod_shown = true
			out_of_both = maxf(out_of_both, _rod_outside(app, stage, waiting))
	_check(was_waiting and packed_in == 1 and not waiting.running() and not rod_shown and out_of_both <= 0.0 and not b.is_fishing(),
		"a hat put on as it fishes, which takes its window over its pond: it packs up at once (in %d frames), its rod put away rather than wound in (%.0f px of it in neither window)" % [packed_in, out_of_both])
	app.start_fishing(stage)
	var again := app.fishing_of(stage)
	var now_clear := again != null and float(again.get("_gap")) == Fishing.pond_gap(b) and float(again.get("_gap")) > bare \
			and not Rect2(stage.screen_rect()).intersects(again.pond)
	for i in range(60 * 2):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	stage.set_hat("")
	for i in range(30):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)
	_check(now_clear and again.running() and again.phase != Fishing.Phase.PACKING_UP and again.holding(),
		"sent fishing again, its pond keeps clear of its window in the hat; and taking the hat off leaves it fishing")
	app.stop_fishing(stage)
	for i in range(60):
		stage._process(1.0 / 60.0)
		app._process(1.0 / 60.0)

	# Its window grown on its way to fish (a party hat put on as it walks there, round another buddy
	# fishing): it looks again for room from where it stands, and fishes clear of the window it has
	# now, rather than set its pond down where it planned and pack up straight away.
	var now := [0.0]
	var clock := BeatClock.new()
	clock.time_source = func() -> float: return now[0]
	var walker := _fisher(app.library, "kori", clock, Conductor.new(clock), 230.0)
	walker.face(1)
	var others: Array[Vector2] = [Vector2(0.0, 700.0)]
	var walk := Fishing.new(walker, _seeded(61))
	var heard: Array = []
	walk.happened.connect(func(what: String, _detail: String) -> void: heard.append(what))
	var set_off := walk.begin(Fishing.plan(walker, false, others), others) and walk.phase == Fishing.Phase.WALKING
	_fish_for(walk, 0.5, now)
	walker.side_room = party_room
	for i in range(60 * 20):
		_fish_for(walk, 1.0 / 60.0, now)
		if walk.phase >= Fishing.Phase.CASTING or not walk.running():
			break
	var walked_gap := float(walk.get("_gap"))
	var pond_near := walk.pond.position.x if walk.side > 0 else walk.pond.end.x
	_check(set_off and walk.running() and walk.phase >= Fishing.Phase.CASTING and walk.phase < Fishing.Phase.PACKING_UP
		and walked_gap == Fishing.pond_gap(walker) and absf(pond_near - walker.foot_x) > party_room * walker.height
		and heard.count("fish") == 1 and not heard.has("no_room"),
		"a hat put on as it walks to its spot: it looks again from there and fishes with its pond clear of its wider window (%.2f heights off, %s)" % [walked_gap, heard])
	walk.stop()
	_fish_for(walk, 1.0, now)

	Fishing.wait_scale = 1.0
	stage.set_hat("")
	for c in app.catches:
		c.fading = FishingCatch.FADE_SECONDS
	app._process(1.0 / 60.0)
	stage.window.free()
	app.library.close_all()
	app.free()


## How far (in pixels) the point of [param session]'s rod and line furthest outside both
## [param stage]'s window and the pond's window lies outside them, the line as FishingArt.draw_gear
## draws it: 0 when every point is in one window or the other (to half a pixel), -1 when the pond
## has no window.
func _rod_outside(app: BuddyDesktopApp, stage: MateStage, session: Fishing) -> float:
	var pond_window: Window = null
	if app._fishing_view != null:
		for child in app._fishing_view.get_children():
			if child is Window and (child as Window).get_child(0) is FishingView.PondCanvas and not child.is_queued_for_deletion():
				pond_window = child
	if pond_window == null:
		return -1.0
	var b := stage.brain
	var rod := FishingRod.pose(b, stage.character, Vector2(b.foot_x, b.foot_y).round(), b.height, session.rod_angle, session.rod_bend)
	var points := rod.points.duplicate()
	if not rod.held:
		points.append_array(PackedVector2Array([rod.stick_from, rod.stick_to]))
	var tip := rod.tip()
	var end := session.hook_at if session.hooked >= 0 else session.float_at
	var sag := 0.0
	if session.hooked < 0 and not session.taut and session.cast_out:
		sag = minf(0.12 * b.height, 0.25 * tip.distance_to(end))  # (slack: it hangs in a curve)
	for i in range(1, 17):
		points.append(tip.lerp(end, i / 16.0) + Vector2(0.0, sag * sin(PI * i / 16.0)))
	var windows: Array[Rect2] = [Rect2(stage.window.position, stage.window.size).grow(0.5),
		Rect2(pond_window.position, pond_window.size).grow(0.5)]
	var worst := 0.0
	for p in points:
		var nearest := INF
		for w in windows:
			nearest = minf(nearest, maxf(maxf(w.position.x - p.x, p.x - w.end.x), maxf(w.position.y - p.y, p.y - w.end.y)))
		worst = maxf(worst, nearest)
	return worst


## A buddy with something in its hands that it puts away to fish, as Twiga, Lark and Rowan do: it
## has fish_stow, fish_unstow and fish_walk clips, each of which can be made to take a while to
## read ([member coming]). Its hand holds the rod in fish_hold and fish_reel.
class PropStandIn extends CharacterBase:
	const CLIPS := {"idle": 8.0, "walk": 0.6, "fish_hold": 4.0, "fish_reel": 0.8, "fish_stow": 1.2,
		"fish_unstow": 1.0, "fish_walk": 0.6}
	var coming := {}
	func _init() -> void:
		id = "prop_stand_in"
		display_name = "Prop stand-in"
	func has_clip(clip: String) -> bool:
		return CLIPS.has(clip)
	func clip_seconds(clip: String) -> float:
		return CLIPS.get(clip, 0.0)
	func readiness(clip: String) -> Readiness:
		return Readiness.COMING if coming.has(clip) else Readiness.READY
	func grip(frame: CharacterFrame) -> Vector2:
		return Vector2(0.25, -0.35) if frame.clip == "fish_hold" or frame.clip == "fish_reel" else Vector2(NAN, NAN)


## A buddy made of pictures whose clips take a while to be read (until [member ready]), for the
## checks.
class SlowClipStandIn extends CharacterBase:
	var ready := false
	func _init() -> void:
		id = "slow_stand_in"
		display_name = "Slow stand-in"
	func readiness(_clip: String) -> Readiness:
		return Readiness.READY if ready else Readiness.COMING
