extends SceneTree
## Measures how fast Buddy Studio Desktop is, for finding slow spots and checking that a
## change did not add one. It is not part of the app or of the builds.
##
## Everything that needs no window (loading, the brain, drawing, GIFs):
## [codeblock]
## godot --headless --path . -s tools/benchmark.gd
## [/codeblock]
## The whole app, in a real window, with several mates (needs a display):
## [codeblock]
## BENCH=app BENCH_MATES=4 BENCH_SECONDS=20 godot --path . -s tools/benchmark.gd -- --fresh
## [/codeblock]
## Settings come from environment variables, as the app reads the command line itself:
## [br]- BENCH: which parts to run, separated by commas: load, brain, draw, gif, app
##   (default: load,brain,draw,gif).
## [br]- BENCH_CHARACTERS: which characters (folder names, commas); default every one.
## [br]- BENCH_MATES, BENCH_SECONDS, BENCH_DANCE (1 to start the dance party), BENCH_STILL (1: the
##   mates neither wander nor start dances by themselves, as on a quiet desktop): for "app".
## [br]- BENCH_SOAK (1: every 15 seconds switch every mate to another character and the dance
##   party on or off, and print the memory, to show it settles rather than grows): for "app".
## [br]- BENCH_FRAMES: how many frames the brain and drawing parts simulate (default 1200).
## [br]- BENCH_HAT, BENCH_COLOUR: for "draw", every mate wears this hat ([constant HatArt.HATS]) and is
##   shown in this colour variant ([constant ColourVariants.VARIANTS]); default none. (For "app", the
##   app's own --hat and --colour do the same.)
##
## Times are wall-clock times on this machine; compare runs on the same machine.

## A [MateView] that adds up how long its drawing takes.
class TimedView extends MateView:
	var draw_usec := 0
	var draws := 0

	func _draw() -> void:
		var started := Time.get_ticks_usec()
		super._draw()
		draw_usec += Time.get_ticks_usec() - started
		draws += 1


var _parts := PackedStringArray()
var _only := PackedStringArray()
var _frames := 1200
var _started := false


func _initialize() -> void:
	_parts = _env("BENCH", "load,brain,draw,gif").split(",", false)
	_only = _env("BENCH_CHARACTERS", "").split(",", false)
	_frames = int(_env("BENCH_FRAMES", "1200"))


func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_run.call_deferred()
	return false


func _run() -> void:
	print("Buddy Studio Desktop benchmark, Godot %s, %s, %d CPU threads" % [
		Engine.get_version_info().string, OS.get_name(), OS.get_processor_count()])
	if "app" in _parts:
		await _bench_app()
	else:
		Engine.max_fps = 0  # (simulated frames need not wait for the screen)
		if "load" in _parts:
			_bench_load()
		if "brain" in _parts:
			_bench_brain()
		if "draw" in _parts:
			await _bench_draw()
		if "gif" in _parts:
			_bench_gif()
	BackgroundWork.stop()  # (Godot cannot quit while background work is queued)
	quit()


static func _env(name: String, fallback: String) -> String:
	var value := OS.get_environment(name)
	return value if value != "" else fallback


func _ids(library: CharacterLibrary) -> Array[String]:
	var ids: Array[String] = []
	for info in library.available():
		if _only.is_empty() or info.id in _only:
			ids.append(info.id)
	return ids


# ---- Loading --------------------------------------------------------------------------------

func _bench_load() -> void:
	print("\nLoading (open = the idle clip; then every other clip, one at a time, on this thread)")
	print("  %-10s %8s %8s %10s   %s" % ["character", "open ms", "all ms", "all MB", "slowest clip"])
	var library := CharacterLibrary.new()
	library.workshop = []  # (no Steam here, and no Workshop buddies to ask it for)
	library.scan()
	for id in _ids(library):
		var info := library.find(id)
		if info.drawn:
			continue
		var started := Time.get_ticks_usec()
		var result: Variant = SpritePackLoader.load_pack(id, info.folder)
		var open_ms := (Time.get_ticks_usec() - started) / 1000.0
		if not result is SpriteCharacter:
			print("  %-10s could not be loaded: %s" % [id, result])
			continue
		var character: SpriteCharacter = result
		var slowest := ""
		var slowest_ms := 0.0
		started = Time.get_ticks_usec()
		for key: String in character.clip_names():
			var clip_started := Time.get_ticks_usec()
			character.get_clip(key).frames(true)
			var ms := (Time.get_ticks_usec() - clip_started) / 1000.0
			if ms > slowest_ms:
				slowest_ms = ms
				slowest = key
		var all_ms := (Time.get_ticks_usec() - started) / 1000.0
		print("  %-10s %8.0f %8.0f %10.1f   %s (%.0f ms)" % [id, open_ms, all_ms, character.bytes_in_memory() / 1e6,
			slowest, slowest_ms])
		character.close()


# ---- The brain ------------------------------------------------------------------------------

func _bench_brain() -> void:
	print("\nBrain: microseconds per update, %d frames at 60 a second (half wandering, half dancing)" % _frames)
	var library := CharacterLibrary.new()
	library.workshop = []  # (no Steam here, and no Workshop buddies to ask it for)
	library.scan()
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var settings := AppSettings.new()
	settings.persist = false
	for id in _ids(library):
		var character := library.load_character(id)
		var brain := _new_brain(clock, conductor, settings, character)
		var started := Time.get_ticks_usec()
		for i in range(_frames):
			if i == _frames / 2:
				brain.start_random_dance(8)
			brain.update(1.0 / 60.0)
		var per := (Time.get_ticks_usec() - started) / float(_frames)
		print("  %-10s %7.1f us" % [id, per])
	library.close_all()


static func _new_brain(clock: BeatClock, conductor: Conductor, settings: AppSettings, character: CharacterBase) -> MateBrain:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var brain := MateBrain.new(clock, conductor, settings, character, rng)
	brain.height = 150.0
	brain.left_x = 0.0
	brain.right_x = 1600.0
	brain.floor_y = 900.0
	brain.place(800.0, 900.0)
	return brain


# ---- Drawing --------------------------------------------------------------------------------

func _bench_draw() -> void:
	print("\nDrawing: microseconds per frame in _draw (shadow, character, hat, particles), %d frames%s" % [_frames,
		", wearing %s, in %s" % [_env("BENCH_HAT", "no hat"), _env("BENCH_COLOUR", "its own colours")]])
	print("  (headless, so this is the script's own work; the graphics driver's is not included)")
	var library := CharacterLibrary.new()
	library.workshop = []  # (no Steam here, and no Workshop buddies to ask it for)
	library.clips_on_demand = false
	library.scan()
	var clock := BeatClock.new()
	var conductor := Conductor.new(clock)
	var settings := AppSettings.new()
	settings.persist = false
	for id in _ids(library):
		var character := library.load_character(id)
		var brain := _new_brain(clock, conductor, settings, character)
		var view := TimedView.new()
		view.brain = brain
		view.character_height = 150.0
		view.use_character(character)
		view.set_look(_env("BENCH_HAT", ""), _env("BENCH_COLOUR", ""))
		root.add_child(view)
		for i in range(_frames):
			if i == _frames / 2:
				brain.start_random_dance(8)
			brain.update(1.0 / 60.0)
			view.queue_redraw()
			await process_frame
		var per := view.draw_usec / float(maxi(1, view.draws))
		print("  %-10s %7.1f us   (%d frames drawn)" % [id, per, view.draws])
		view.queue_free()
	library.close_all()


# ---- GIFs -----------------------------------------------------------------------------------

func _bench_gif() -> void:
	print("\nGIFs: encoding and decoding an animation, as exporting and importing do")
	for case in [["sherlock", "dance_violin_solo"], ["kori", "idle"], ["pebble", "dance_fish_snack"]]:
		var dir := "res://characters/%s" % case[0]
		var clip: Variant = FrameExporter.clip_frames(dir, case[1])
		if clip is String:
			print("  %s %s: %s" % [case[0], case[1], clip])
			continue
		var frames: Array[Image] = (clip as FrameExporter.Clip).frames
		var size := frames[0].get_size()
		var started := Time.get_ticks_usec()
		var bytes := GifEncoder.encode(frames, (clip as FrameExporter.Clip).durations)
		var encode_ms := (Time.get_ticks_usec() - started) / 1000.0
		started = Time.get_ticks_usec()
		var decoded: Variant = GifDecoder.decode(bytes)
		var decode_ms := (Time.get_ticks_usec() - started) / 1000.0
		var ok := decoded is GifDecoder.Decoded and (decoded as GifDecoder.Decoded).frames.size() == frames.size()
		print("  %-26s %3d frames of %dx%d: encode %6.0f ms, decode %6.0f ms, %4d KB%s" % [
			"%s %s" % case, frames.size(), size.x, size.y, encode_ms, decode_ms, bytes.size() / 1024,
			"" if ok else "  (DECODE MISMATCH)"])


# ---- The whole app --------------------------------------------------------------------------

func _bench_app() -> void:
	var mates := int(_env("BENCH_MATES", "1"))
	var seconds := float(_env("BENCH_SECONDS", "15"))
	var dance := _env("BENCH_DANCE", "0") == "1"
	var still := _env("BENCH_STILL", "0") == "1"
	var soak := _env("BENCH_SOAK", "0") == "1"
	var started_ms := Time.get_ticks_msec()
	root.add_child(load("res://main.tscn").instantiate())
	var app: Node = root.get_child(root.get_child_count() - 1)
	await process_frame
	await process_frame
	print("\nApp: started in %d ms (to its first frames)" % (Time.get_ticks_msec() - started_ms))
	var stages: Array = app.get("stages")
	var library: CharacterLibrary = app.get("library")
	var ids := _ids(library)
	for i in range(mates - stages.size()):
		app.call("add_mate", ids[i % ids.size()])
	if still:
		var settings: AppSettings = app.get("settings")
		settings.wander = false
		settings.auto_dance = false
	await create_timer(3.0).timeout  # let them drop in and settle
	if dance:
		app.call("set_party", true)
	var cpu_before := _cpu_seconds()
	var wall_before := Time.get_ticks_usec()
	var rss_before := _rss_mb()
	var process := PackedFloat64Array()
	var frames := 0
	var end_at := Time.get_ticks_msec() + int(seconds * 1000.0)
	var next_change := Time.get_ticks_msec() + 15000
	var round := 0
	while Time.get_ticks_msec() < end_at:
		await process_frame
		process.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
		frames += 1
		if soak and Time.get_ticks_msec() >= next_change:
			next_change += 15000
			round += 1
			for i in range(stages.size()):
				(stages[i] as MateStage).set_character(ids[(i + round) % ids.size()])
			app.call("set_party", round % 2 == 1)
			print("  after %3d s: %4.0f MB, textures %5.1f MB, %d objects, %d resources" % [round * 15, _rss_mb(),
				Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1e6,
				Performance.get_monitor(Performance.OBJECT_COUNT), Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT)])
	var wall := (Time.get_ticks_usec() - wall_before) / 1e6
	var cpu := _cpu_seconds() - cpu_before
	process.sort()
	var total := 0.0
	for v in process:
		total += v
	print("App: %d mates%s for %.0f s: %.1f frames a second" % [stages.size(),
		" dancing" if dance else (" standing still" if still else " going about"), wall, frames / wall])
	print("  time in the scripts per frame: %.2f ms on average, %.2f ms at the 95th percentile, %.2f ms at worst" % [
		total / maxi(1, process.size()), process[int(process.size() * 0.95)] if not process.is_empty() else 0.0,
		process[process.size() - 1] if not process.is_empty() else 0.0])
	if cpu >= 0.0:
		print("  CPU: %.0f%% of one core (the whole process, drawing included)" % (100.0 * cpu / wall))
	print("  memory: %.0f MB (was %.0f MB when measuring began), textures %.1f MB, %d objects" % [
		_rss_mb(), rss_before, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1e6,
		Performance.get_monitor(Performance.OBJECT_COUNT)])
	app.call("quit")


## The process's CPU time so far, in seconds (Linux only; -1 elsewhere).
static func _cpu_seconds() -> float:
	var stat := FileAccess.open("/proc/self/stat", FileAccess.READ)
	if stat == null:
		return -1.0
	var fields := stat.get_line().get_slice(") ", 1).split(" ")
	# utime and stime are fields 14 and 15 of the line, 12 and 13 after the name.
	return (int(fields[11]) + int(fields[12])) / 100.0


## How much memory the process holds, in MB (Linux only; Godot's own count elsewhere).
static func _rss_mb() -> float:
	var status := FileAccess.open("/proc/self/status", FileAccess.READ)
	if status != null:
		while not status.eof_reached():
			var line := status.get_line()
			if line.begins_with("VmRSS:"):
				return int(line.split(" ", false)[1]) / 1024.0
	return OS.get_static_memory_usage() / 1e6
