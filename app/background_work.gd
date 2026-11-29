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
##
## [b]Work whose owner is let go of.[/b] A [Callable] does not keep its object: if work is
## posted as a method of an object (a clip, a character) and that object is let go of while the
## work waits for a thread, the thread finds nothing there when it gets to it. (And a method that
## is running keeps its object, which is then deleted on the pool's thread when it ends.) So the
## work for a buddy is posted as a static function that is handed what it needs, never the clip
## or the character itself (see [LazyClip] and [SpriteCharacter]): letting go of one never waits
## for its work, and the work never finds it gone. Whoever lets go of a piece of work without
## waiting for it hands its task to [method forget], as Godot needs every task waited for once.
## As a last line of defence, work whose object has gone all the same is not run (see
## [method abandoned]), and work that fails is still counted as finished, so [method stop] is
## never left waiting for it.

## How long [method stop] waits before giving up, in milliseconds.
const STOP_TIMEOUT_MS := 20000

static var _mutex := Mutex.new()
static var _running := 0  # started and not finished yet
static var _stopped := false
static var _forgotten: Array[int] = []  # tasks handed to forget() and not waited for yet
static var _abandoned := 0  # work not run because its object had gone (see abandoned())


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
	_wait_for_forgotten(false)
	return WorkerThreadPool.add_task(Callable(BackgroundWork, "_run").bind(work, description), false, description)


## Takes over waiting for the task [param task_id] (from [method post]) from whoever posted it,
## for work nobody wants any more (a clip let go of before it was decoded, say): Godot keeps every
## task until something waits for it. A finished task is waited for at once; one that is still
## queued or running is waited for once it has finished, by a later [method post] or by
## [method stop]. Never waits for one that has not finished, so it can be called anywhere, at
## any time, on any thread. Ids below 0 are ignored. Call it at most once for a task, and only
## for one nothing else waits for.
static func forget(task_id: int) -> void:
	if task_id < 0:
		return
	_mutex.lock()
	# (Once stop() has seen everything finish, this one has too, or will in a moment.)
	var finished := WorkerThreadPool.is_task_completed(task_id) or (_stopped and _running == 0)
	if not finished:
		_forgotten.append(task_id)
	_mutex.unlock()
	if finished:
		WorkerThreadPool.wait_for_task_completion(task_id)


## How many tasks handed to [method forget] have not been waited for yet.
static func forgotten() -> int:
	_mutex.lock()
	var count := _forgotten.size()
	_mutex.unlock()
	return count


## How many pieces of work were not run because the object they belonged to had gone by the time
## a thread got to them (see the class description). Nothing the app posts should ever add to
## this; each one is in the log.
static func abandoned() -> int:
	_mutex.lock()
	var count := _abandoned
	_mutex.unlock()
	return count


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
	_wait_for_forgotten(true)
	return true


## Lets work start again after [method stop]. Only for tests, which stop it and carry on.
static func restart() -> void:
	_mutex.lock()
	_stopped = false
	_mutex.unlock()


# Waits for the tasks handed to forget() that have finished, or with every_one true (once
# nothing is running any more) for all of them. Each is taken off the list before it is waited
# for, so no two threads ever wait for the same one.
static func _wait_for_forgotten(every_one: bool) -> void:
	var finished: Array[int] = []
	_mutex.lock()
	for task_id in _forgotten.duplicate():
		if every_one or WorkerThreadPool.is_task_completed(task_id):
			finished.append(task_id)
			_forgotten.erase(task_id)
	_mutex.unlock()
	for task_id in finished:
		WorkerThreadPool.wait_for_task_completion(task_id)


# Runs on one of the pool's threads. Whatever happens to the work, it is counted as finished.
static func _run(work: Callable, description: String) -> void:
	if work.is_valid():
		_call(work)
	else:
		_mutex.lock()
		_abandoned += 1
		_mutex.unlock()
		Log.error("'%s' was not run: what it belonged to had gone" % description)
	_mutex.lock()
	_running -= 1
	_mutex.unlock()


# Calls work. On its own so that if the call itself fails (its object went just now), only this
# function stops, and _run still counts the work as finished.
static func _call(work: Callable) -> void:
	work.call()
