extends SceneTree
## Automatic checks for the engine, the character system and the toolkit. Run them from the project
## folder with:
## [codeblock]
## godot --headless --import            # once, so Godot knows every class
## godot --headless -s tests/run_tests.gd
## [/codeblock]
## Every check prints "ok" or "FAIL"; the run ends with a summary, and the exit code is 0
## only if everything passed (handy for automatic builds).

var _passed := 0
var _failed := 0
var _frames_run := 0
var _fit_form: Control  # see _start_text_fit()

## Scratch folder for the toolkit tests; deleted again at the end.
const SCRATCH := "user://_tests"


func _initialize() -> void:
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
	_test_sherlock()
	_test_dracula()
	_test_pebble()
	_test_scarecrow()
	_test_jester()
	_test_bard_and_swordsman()
	_test_image_template()
	_test_sprite_maps()
	_test_clip_check()
	_test_background_work()
	_test_painter()
	_test_remix()
	_test_brain()
	_test_actions()
	_test_crowd()
	_test_floor()
	_test_break_reminders()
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
	_test_steam()
	_test_autostart()
	_test_desktop()
	_test_taskbar()


## The rest of the checks put windows together, which needs the scene tree to be running; it
## is not yet in _initialize, so they run in the first frame instead. (One looks at text Godot
## lays out as it draws, so the run ends a few frames later.)
func _process(_delta: float) -> bool:
	_frames_run += 1
	if _frames_run == 1:
		_test_studio()
		_test_screen_scale()
		_test_importer()
		_start_text_fit()
	if _frames_run < 4:
		return false
	_finish_text_fit()
	# The switched-off Steam the Studio asked for is a node outside the tree: tidy it away.
	SteamService.current().free()
	SteamService.use(null)
	print("")
	print("%d passed, %d failed" % [_passed, _failed])
	BackgroundWork.stop()  # (Godot cannot quit while background work is queued)
	quit(0 if _failed == 0 else 1)
	return true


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
	_check(kori.clip_names().size() == 11, "eleven clips")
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
	print("Sherlock (picture character drawn with tools/chibi_art.py)")
	var result: Variant = SpritePackLoader.load_pack("sherlock", "res://characters/sherlock")
	_check(result is SpriteCharacter, "Sherlock loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var sherlock: SpriteCharacter = result
	_check(sherlock.load_now(true) and sherlock.problem() == "", "every clip of Sherlock decodes")
	_check(sherlock.display_name == "Sherlock" and is_equal_approx(sherlock.preferred_height, 173.0) and sherlock.clip_names().size() == 10,
		"name, height and ten clips")
	var dance_names := _dance_names(sherlock)
	_check(dance_names == ["Glass Wave", "Elementary!", "On the Case", "Violin Solo"], "dances in order: %s" % [dance_names])
	# Frames that are the same as the one before are saved once, with a longer time.
	var idle := sherlock.get_clip("idle").frames(true)
	_check(idle.frame_count() == 53 and is_equal_approx(idle.duration(), 8.0), "idle has 53 frames over 8 s")
	_check(is_equal_approx(sherlock.get_clip("dance_violin_solo").seconds, 4.0), "Violin Solo lasts four seconds")
	# The long dance is saved at 70% size, to keep its memory down, and drawn back up to full size.
	var case := sherlock.get_clip("dance_on_the_case")
	_check(is_equal_approx(case.seconds, 9.6) and absf(case.frames(true).scale - 1.0 / 0.7) < 0.001,
		"On the Case lasts 9.6 s and is drawn at 1/0.7 of its saved size")
	_check(_unshrunk(sherlock), "no clip of Sherlock is shrunk on loading")
	sherlock.close()


func _test_dracula() -> void:
	print("Dracula (picture character drawn with tools/chibi_art.py)")
	var result: Variant = SpritePackLoader.load_pack("dracula", "res://characters/dracula")
	_check(result is SpriteCharacter, "Dracula loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var dracula: SpriteCharacter = result
	_check(dracula.load_now(true) and dracula.problem() == "", "every clip of Dracula decodes")
	_check(dracula.display_name == "Dracula" and is_equal_approx(dracula.preferred_height, 162.0) and dracula.clip_names().size() == 9,
		"name, height and nine clips")
	var dance_names := _dance_names(dracula)
	_check(dance_names == ["Cape Swish", "Bat Swarm", "Night Flight"], "dances in order: %s" % [dance_names])
	var idle := dracula.get_clip("idle").frames(true)
	_check(idle.frame_count() == 120 and is_equal_approx(idle.duration(), 8.0), "idle has 120 frames over 8 s")
	var flight := dracula.get_clip("dance_night_flight")
	_check(is_equal_approx(flight.seconds, 10.0) and absf(flight.frames(true).scale - 1.0 / 0.6) < 0.001,
		"Night Flight lasts 10 s and is drawn at 1/0.6 of its saved size")
	_check(not dracula.has_clip("action_bat_swarm") and dracula.has_clip("dance_bat_swarm"), "Bat Swarm is a dance")
	_check(_unshrunk(dracula), "no clip of Dracula is shrunk on loading")
	dracula.close()


func _test_pebble() -> void:
	print("Pebble (picture character drawn with tools/chibi_art.py)")
	var result: Variant = SpritePackLoader.load_pack("pebble", "res://characters/pebble")
	_check(result is SpriteCharacter, "Pebble loads: %s" % (result if result is String else "yes"))
	if not result is SpriteCharacter:
		return
	var pebble: SpriteCharacter = result
	_check(pebble.load_now(true) and pebble.problem() == "", "every clip of Pebble decodes")
	_check(pebble.display_name == "Pebble" and is_equal_approx(pebble.preferred_height, 156.0) and pebble.clip_names().size() == 10,
		"name, height and ten clips")
	var dance_names := _dance_names(pebble)
	_check(dance_names == ["Flipper Flap", "Belly Slide", "Fish Snack", "Snow Day"], "dances in order: %s" % [dance_names])
	var idle := pebble.get_clip("idle").frames(true)
	_check(idle.frame_count() == 74 and is_equal_approx(idle.duration(), 8.0), "idle has 74 frames over 8 s")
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
			and scarecrow.clip_names().size() == 10, "name, height and ten clips")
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
	_check(jester.display_name == "Jester" and is_equal_approx(jester.preferred_height, 208.0) and jester.clip_names().size() == 10,
		"name, height and ten clips")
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
	_check(ember.clip_names().size() == 10, "ten clips")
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


## Lark the bard and Rowan the swordsman: drawn by characters/<id>/_source/make_frames.py with the
## kit in characters/_chibi, saved as WebP sprite sheets.
func _test_bard_and_swordsman() -> void:
	print("Lark and Rowan (picture characters drawn by the chibi kit)")
	var expected := {
		"lark": ["Lark", 167.0, 10, ["Strum Along", "Ballad", "Grand Finale", "Jig"]],
		"rowan": ["Rowan", 162.0, 9, ["Sword Swing", "Knight's Salute", "Whirlwind"]],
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
	var wanted := ["remix", "kori", "ember", "sherlock", "dracula", "pebble", "scarecrow", "jester", "lark", "rowan"]
	_check(wanted.all(func(id: String) -> bool: return ids.has(id)), "the library finds every character that comes with the app: %s" % [ids])
	_check(not ids.has("_chibi"), "the library skips the drawing kit")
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
	for id in ["remix", "kori", "ember", "sherlock", "dracula", "pebble", "scarecrow", "jester", "lark", "rowan"]:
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
	library.close_all()


func _test_crowd() -> void:
	print("The other mates")
	var clock := BeatClock.new()
	var now := [0.0]
	clock.time_source = func() -> float: return now[0]
	var conductor := Conductor.new(clock)
	var settings := _quiet_settings()
	settings.mingle = false
	var library := CharacterLibrary.new()
	library.scan()
	var remix := library.load_character("remix")
	var crowd := Crowd.new(clock, conductor)
	var one := _standing_brain(remix, settings, clock, conductor, 800.0, 1)
	var two := _standing_brain(remix, settings, clock, conductor, 800.0, 2)
	crowd.add(one)
	crowd.add(two)
	_check(one.crowd() == crowd and crowd.mates.size() == 2, "mates join the crowd")

	# Two on the very same spot step apart.
	_run([one, two], 1.0, now)
	_check(absf(one.foot_x - two.foot_x) >= one.half_width() + two.half_width() - 2.0,
		"two mates on the same spot step apart: %d apart" % absf(one.foot_x - two.foot_x))

	# Carried into another, it pushes it along the floor.
	one.place(600.0, 900.0)
	two.place(800.0, 900.0)
	_run([one, two], 0.2, now)
	one.begin_drag()
	for i in range(30):
		one.drag_to(600.0 + i * 5.0, 900.0)
		_run([one, two], 1.0 / 60.0, now)
	_check(two.foot_x > 800.0 and two.state != MateBrain.State.FALL and is_equal_approx(two.foot_y, 900.0),
		"a carried mate pushes another along the floor: %d" % two.foot_x)
	one.end_drag()

	# Thrown hard at another, it bounces off, and the other is knocked flying.
	one.place(500.0, 880.0)
	two.place(800.0, 900.0)
	one.drop(26.0 * 150.0, 0.0)
	var knocked := false
	for _i in range(120):
		now[0] += 1.0 / 60.0
		one.update(1.0 / 60.0)
		two.update(1.0 / 60.0)
		knocked = knocked or two.state == MateBrain.State.FALL
	_check(knocked, "thrown hard at another, it knocks it flying")
	_run([one, two], 3.0, now)
	_check(is_equal_approx(one.foot_y, 900.0) and is_equal_approx(two.foot_y, 900.0), "and both land on the floor again")

	settings.collide = false
	one.place(800.0, 900.0)
	two.place(800.0, 900.0)
	_run([one, two], 1.0, now)
	_check(is_equal_approx(one.foot_x, two.foot_x), "with \"Bump into each other\" off, they pass through each other")
	settings.collide = true

	# Meeting up: two mates a little way apart get together, say hello and dance in step.
	settings.mingle = true
	settings.wander = true
	one.place(500.0, 900.0)
	two.place(900.0, 900.0)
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

	crowd.remove(two)
	_check(two.crowd() == null and crowd.mates == [one], "a mate that goes leaves the crowd")
	crowd.clear()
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
	library.close_all()


func _test_languages() -> void:
	print("Languages")
	var codes := []
	for entry: Array in Labels.languages():
		codes.append(entry[0])
	_check(codes == ["en", "ja", "zh_CN"] and Labels.languages()[1][1] == "日本語" and Labels.languages()[2][1] == "简体中文",
		"English, Japanese and Chinese, each named in itself: %s" % [codes])
	_check(Labels.best_language("ja_JP") == "ja" and Labels.best_language("zh_CN") == "zh_CN"
		and Labels.best_language("zh_Hans_SG") == "zh_CN" and Labels.best_language("zh") == "zh_CN"
		and Labels.best_language("zh_TW") == "en" and Labels.best_language("zh_Hant") == "en"
		and Labels.best_language("fr_FR") == "en" and Labels.best_language("") == "en",
		"the computer's language picks the translation that fits it (none for traditional characters)")
	_check(Labels.steam_locale("schinese") == "zh_CN" and Labels.steam_locale("japanese") == "ja"
		and Labels.steam_locale("klingon") == "", "Steam's language names")
	_check(Labels.resolve("ja") == "ja" and Labels.resolve("xx") == Labels.resolve(""), "a choice the app has is used as it is")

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
	var pattern := RegEx.create_from_string("\"((?:app|menu|routine|studio|settings|editor|preview|help|break)\\.[a-z0-9_]+)\"")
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
	_check(CommandLine.parse(PackedStringArray(["--inside"])).inside and not studio.inside, "--inside keeps the mates in the app's window")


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
	_check(installed is SpriteCharacter and (installed as SpriteCharacter).clip_names().size() == 10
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
		"most_mates", "characters_seen", "minutes", "buddies_made", "exports", "workshop_shares", "workshop_buddies"]
	var ids := {}
	var unknown := PackedStringArray()
	for d in a.definitions:
		ids[d.id] = true
		if not counters.has(d.stat):
			unknown.append(d.stat)
	_check(a.definitions.size() == 23 and ids.size() == 23, "23 achievements, each with an id of its own")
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
	_check(not a.is_unlocked("SHARING_IS_CARING") and a.shown().size() == 21,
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
	_check(a.shown().size() == 23 and a.is_unlocked("SHARING_IS_CARING"),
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
