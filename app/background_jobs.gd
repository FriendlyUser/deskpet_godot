class_name BackgroundJobs
extends Node
## Runs slow work (adding buddies, exports, checking a character's files) on a background
## thread, and hands the result back on the main thread, so nothing on screen ever freezes.
##
## Add one as a child of whatever needs it (the app has one, and so does Buddy Studio):
## [codeblock]
## jobs.run(func() -> Array: return BuddyImporter.import_paths(files, dest),
##     func(results: Variant) -> void: show(results))
## [/codeblock]
## It only looks for finished jobs while there are some, and when it leaves the scene it lets
## the ones still running finish, so nothing is left half-written.

# Each job is {"task": id, "result": [value], "done": Callable}.
var _jobs: Array[Dictionary] = []


func _ready() -> void:
	set_process(false)


## Runs [param work] on a background thread, then [param done] with what it returned, on the
## main thread. [param what] names the job in Godot's debugger.
## [br]Once the app has started quitting ([method BackgroundWork.stop]) nothing new starts:
## neither [param work] nor [param done] is called.
func run(work: Callable, done: Callable, what: String = "Buddy Studio Desktop job") -> void:
	var job := {"result": [], "done": done}
	job["task"] = BackgroundWork.post(func() -> void: (job["result"] as Array).append(work.call()), what)
	if job["task"] < 0:
		return
	_jobs.append(job)
	set_process(true)


## True while a job is still running.
func busy() -> bool:
	return not _jobs.is_empty()


func _process(_delta: float) -> void:
	for job in _jobs.duplicate():
		if WorkerThreadPool.is_task_completed(job["task"]):
			WorkerThreadPool.wait_for_task_completion(job["task"])
			_jobs.erase(job)
			var result: Array = job["result"]
			(job["done"] as Callable).call(result[0] if not result.is_empty() else null)
	set_process(not _jobs.is_empty())


## Waits for every job still running. Their results are dropped: whoever wanted them is going.
func finish_all() -> void:
	for job in _jobs:
		WorkerThreadPool.wait_for_task_completion(job["task"])
	_jobs.clear()


func _exit_tree() -> void:
	finish_all()
