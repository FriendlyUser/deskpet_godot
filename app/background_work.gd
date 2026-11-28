class_name BackgroundWork
## The one way the app hands work to Godot's thread pool ([WorkerThreadPool]): decoding a
## buddy's animations ([LazyClip]), checking a pack's clips ([SpriteCharacter]) and the jobs of
## [BackgroundJobs], such as adding buddies.
##
## Going through here is what lets the app always quit. As it quits, the app calls
## [method stop]: nothing new starts after that, and [method stop] waits until everything that
## did start has finished, so no work is left waiting for a thread when Godot shuts its thread
## pool down.
##
## [b]Why that matters.[/b] Godot runs only a few low-priority tasks at a time (one, on a
## computer with four threads) and queues the rest. If any task is still in that queue when
## Godot shuts the pool down, the pool's other threads go back to sleep without saying they are
## done, the shutdown waits for them forever, and the process never exits. That is a bug in
## Godot itself (4.7.2 and 4.8 RC 1, and its master branch at the time of writing). Two tasks
## are enough to see it, in a SceneTree script:
## [codeblock]
## func _initialize() -> void:
##     for i in range(2):
##         WorkerThreadPool.add_task(Callable(OS, "delay_msec").bind(300), false)
##     quit()  # the process never exits
## [/codeblock]
## tests/desktop/quit_check.sh checks that the app closes by itself every time.
##
## [Parallel], which some of this work uses, needs nothing here: its threads always finish
## before the call that started them returns.

## How long [method stop] waits before giving up, in milliseconds.
const STOP_TIMEOUT_MS := 20000

static var _mutex := Mutex.new()
static var _running := 0  # started and not finished yet
static var _stopped := false


## Runs [param work] on one of the pool's threads (as low-priority work, so the mates keep the
## other cores) and returns its task id, for [method WorkerThreadPool.wait_for_task_completion].
## [param description] names it in Godot's debugger.
## [br]After [method stop] nothing new starts: [param work] is not run and the answer is -1.
static func post(work: Callable, description: String) -> int:
	_mutex.lock()
	if _stopped:
		_mutex.unlock()
		return -1
	_running += 1
	_mutex.unlock()
	return WorkerThreadPool.add_task(Callable(BackgroundWork, "_run").bind(work), false, description)


## How many pieces of work have started and not finished yet.
static func running() -> int:
	_mutex.lock()
	var count := _running
	_mutex.unlock()
	return count


## True once [method stop] has been called: no new work starts.
static func is_stopped() -> bool:
	_mutex.lock()
	var stopped := _stopped
	_mutex.unlock()
	return stopped


## Lets no new work start, then waits until everything that started has finished (at most
## [param timeout_ms]). Returns true if it all did. Called as the app quits.
static func stop(timeout_ms: int = STOP_TIMEOUT_MS) -> bool:
	_mutex.lock()
	_stopped = true
	_mutex.unlock()
	var give_up := Time.get_ticks_msec() + timeout_ms
	while running() > 0:
		if Time.get_ticks_msec() >= give_up:
			Log.error("%d piece(s) of background work had still not finished after %d s; quitting anyway" % [
				running(), timeout_ms / 1000])
			return false
		OS.delay_msec(1)
	return true


## Lets work start again after [method stop]. Only for tests, which stop it and carry on.
static func restart() -> void:
	_mutex.lock()
	_stopped = false
	_mutex.unlock()


# Runs on one of the pool's threads.
static func _run(work: Callable) -> void:
	work.call()
	_mutex.lock()
	_running -= 1
	_mutex.unlock()
