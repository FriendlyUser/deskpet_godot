class_name Parallel
## Shares out a job made of many separate pieces over a few threads: the frames of an animation
## being loaded, or GIF frames being packed or unpacked.
##
## Each thread works through its own run of the pieces and hands back its own answers, which
## are put together in order at the end, so no thread writes to anything another one reads.

## The most threads one job uses. A machine with fewer cores gets fewer, keeping one core free
## for drawing the mates.
const MAX_THREADS := 4

## False does every job on the calling thread (tests use it to check a job gives exactly the
## same answer either way).
static var enabled := true


## [param work] done to each item, in order: an Array of [code]work.call(item)[/code].
## Jobs of fewer than [param smallest] items, and machines with two cores or fewer, do it all on
## the calling thread.
static func map(items: Array, work: Callable, smallest: int = 8) -> Array:
	return map_parts(items, func(part: Array) -> Array: return part.map(work), smallest)


## Like [method map], but [param work] is given a whole run of the items (an Array) and must
## return an Array with one answer per item, in order. That lets each thread keep something of
## its own while it works through its run, such as a cache.
static func map_parts(items: Array, work: Callable, smallest: int = 8) -> Array:
	var helpers := clampi(OS.get_processor_count() - 1, 1, MAX_THREADS)
	if not enabled or items.size() < smallest or helpers <= 1:
		return work.call(items)
	var per := ceili(items.size() / float(helpers))
	var threads: Array[Thread] = []
	for start in range(0, items.size(), per):
		var thread := Thread.new()
		thread.start(work.bind(items.slice(start, mini(start + per, items.size()))))
		threads.append(thread)
	var out := []
	for thread in threads:
		out.append_array(thread.wait_to_finish())
	return out
