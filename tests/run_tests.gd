extends SceneTree
## Automatic checks for the engine and the character system. Run them from the project
## folder with:
## [codeblock]
## godot --headless --import            # once, so Godot knows every class
## godot --headless -s tests/run_tests.gd
## [/codeblock]
## Every check prints "ok" or "FAIL"; the run ends with a summary, and the exit code is 0
## only if everything passed (handy for automatic builds).

var _passed := 0
var _failed := 0


func _initialize() -> void:
	print("DeskDancer tests")
	_test_ease()
	_test_moves()
	_test_sessions()
	_test_settings()
	_test_loader_helpers()
	_test_kori()
	_test_image_template()
	_test_sprite_maps()
	_test_remix()
	_test_brain()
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
	_check(not s.move_enabled("backflip") and s.built_in_moves().size() == 14, "switching a move off")
	for move in Moves.all():
		s.set_move_enabled(move.id, false)
	_check(s.built_in_moves().size() == 15, "with every move off, all count as on")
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
	_check(kori.clip_names().size() == 10, "ten clips")
	var dance_names := []
	for clip in kori.dance_clips:
		dance_names.append(clip.display_name)
	_check(dance_names == ["Cool Moves", "Brr!", "Ice Skate", "Meltdown"], "dances in order: %s" % [dance_names])
	var idle := kori.get_clip("idle").frames(true)
	_check(idle.frame_count() == 83 and is_equal_approx(idle.duration(), 10.0), "idle has 83 frames over 10 s")
	_check(is_equal_approx(kori.get_clip("dance_brr").seconds, 1.0), "Brr! lasts a second")
	kori.close()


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


func _test_remix() -> void:
	print("Remix (drawn character)")
	var library := CharacterLibrary.new()
	library.scan()
	var ids := []
	for info in library.available():
		ids.append(info.id)
	_check(ids.has("remix") and ids.has("kori"), "the library finds Remix and Kori: %s" % [ids])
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
	for id in ["remix", "kori"]:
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
