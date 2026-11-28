extends SceneTree
## Quits the app at the worst moment, and the app must still close by itself.
##
## Five mates switch buddy again and again, with the dance party going on and off. Then every
## mate becomes the same buddy and starts something different (a dance, sitting, sleeping,
## falling, walking), and the app quits two frames later, while those animations are still
## being decoded in the background.
##
## The app once did not close after that. As it quit it let go of every animation, the mates'
## last frame asked for them all again, and the decoding that started then was still queued
## when Godot shut its thread pool down: Godot then never finishes shutting down (see
## [BackgroundWork]). Now nothing new starts once quitting begins, and what had started is
## waited for. Just before Godot shuts the pool down this script prints how much of the app's
## background work is left (it must be none).
##
## Run by tests/desktop/quit_check.sh, which starts it several times and fails if the process
## is still there a while after it says "QUIT NOW", or reports work left over. Linux with X11
## or Xvfb:
## [codeblock]
## xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . -s tests/desktop/quit_check.gd -- --fresh
## [/codeblock]
## QUIT_CHECK_SECONDS (default 8) sets how long the mates switch buddies before the quit.

const SWITCH_EVERY := 0.5
const MATES := 5
## The buddy every mate becomes at the end: its animations are among the largest.
const LAST_BUDDY := "dracula"

var _app: BuddyDesktopApp


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	root.add_child(load("res://main.tscn").instantiate())
	_app = root.get_child(root.get_child_count() - 1) as BuddyDesktopApp
	while _app.stages.is_empty():
		await process_frame
	_app.settings.wander = false
	for i in range(MATES - 1):
		_app.add_mate("kori")
	_app.set_party(true)
	var ids: Array[String] = []
	for info in _app.library.available():
		ids.append(info.id)
	var seconds := float(OS.get_environment("QUIT_CHECK_SECONDS")) if OS.get_environment("QUIT_CHECK_SECONDS") != "" else 8.0
	var round := 0
	var end_at := Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < end_at:
		round += 1
		for i in range(_app.stages.size()):
			var stage: MateStage = _app.stages[i]
			stage.set_character(ids[(round * 3 + i) % ids.size()])
		if round % 4 == 0:
			_app.set_party(not _app.conductor.party_on)
		await create_timer(SWITCH_EVERY).timeout

	# The last switch: the same buddy for every mate, each doing something else, so each
	# wants another of its animations decoded.
	_app.set_party(false)
	for i in range(_app.stages.size()):
		var stage: MateStage = _app.stages[i]
		stage.set_character(LAST_BUDDY)
		match i % 5:
			0:
				stage.brain.start_random_dance()
			1:
				stage.brain.sit()
			2:
				stage.brain.sleep()
			3:
				stage.brain.drop()
			4:
				stage.brain.walk_to(stage.brain.foot_x + 300.0)
	await process_frame
	await process_frame
	print("QUIT NOW after %d switches (%d buddies, %d mates)" % [round + 1, ids.size(), _app.stages.size()])
	_app.quit()


func _finalize() -> void:
	# Godot shuts its thread pool down straight after this.
	print("BACKGROUND WORK LEFT AT EXIT: %d" % BackgroundWork.running())
