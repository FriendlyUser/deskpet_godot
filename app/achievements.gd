class_name Achievements
## Achievements: little moments the player comes across just by living with their buddies (say
## hello with a click, watch a dance, catch a nap, spend an hour together...).
##
## The list is [code]res://config/achievements.json[/code]: each achievement is unlocked when one
## of the counters ("stats") kept here reaches its goal. Progress is saved in
## [code]user://achievements.json[/code], so achievements work in every build, with or without
## Steam; on Steam each one is a Steam achievement as well (same id), sent through
## [SteamService], and the counters listed under "stats" are Steam stats.
##
## The app reports what happens ([method add], [method at_least], [method saw]); everything
## else is worked out here. [signal unlocked] tells the app to show it.

## An achievement was just unlocked (not emitted for ones Steam already had).
signal unlocked(definition: Definition)

## The list of achievements that ships with the app.
const LIST_FILE := "res://config/achievements.json"
## Where progress is saved. (Tests point this somewhere else.)
static var save_path := "user://achievements.json"


## One achievement, as written in the list.
class Definition:
	## Its id, which is also its API name in Steamworks.
	var id := ""
	var name := ""
	var description := ""
	## The counter it watches, and the value that unlocks it.
	var stat := ""
	var goal := 1
	## True to keep the description secret until it is unlocked.
	var hidden := false
	## True for one only Steam can give (the Workshop ones).
	var steam_only := false
	## The features ([Features]) it is about: a build that leaves any of them out neither gives
	## nor shows it.
	var features := PackedStringArray()

	## True if this build has every feature the achievement is about.
	func in_build() -> bool:
		for id in features:
			if not Features.in_build(id):
				return false
		return true

	## True if this computer can do every feature the achievement is about
	## ([method Features.works_here]): Window Seat cannot be had on a Mac, say.
	func works_here() -> bool:
		for id in features:
			if not Features.works_here(id):
				return false
		return true

	## The name to show, in the language in use: the translation's "achievement.<id>.name" (see
	## [Labels]), or [member name] as the list has it.
	func shown_name() -> String:
		return Labels.text("achievement.%s.name" % id, {}, name)

	## The description to show, in the language in use (see [method shown_name]).
	func shown_description() -> String:
		return Labels.text("achievement.%s.description" % id, {}, description) if description != "" else ""


## Every achievement in the list, in order.
var definitions: Array[Definition] = []
## The counters that are also Steam stats.
var steam_stats := PackedStringArray()
## False to keep nothing at all ([code]"achievements": false[/code] in [BuddyConfig]).
var enabled := true
## False for throwaway runs (tests, [code]--fresh[/code]) that must not touch the saved progress.
var persist := true
## Where unlocked achievements also go; null for none.
var steam: SteamService

var _stats: Dictionary = {}  # counter -> int
var _seen: Dictionary = {}  # counter -> {key: true}, for the counters that count different things
var _unlocked: Dictionary = {}  # id -> when (Unix time)
var _dirty := false

static var _current: Achievements = null


## The app's achievements (a switched-off set if the app has none, so callers never check for null).
static func current() -> Achievements:
	if _current == null:
		_current = Achievements.new()
		_current.enabled = false
		_current.persist = false
	return _current


## Makes [param achievements] the set [method current] returns.
static func use(achievements: Achievements) -> void:
	_current = achievements


## Reads the list and the saved progress.
static func load_all(list_file: String = LIST_FILE) -> Achievements:
	var a := Achievements.new()
	a.read_list(list_file)
	if FileAccess.file_exists(save_path):
		a.from_dict(BuddyConfig.read_json_object(save_path))
	return a


## Reads the achievements from [param path] (the commented JSON described at its top).
func read_list(path: String) -> void:
	definitions.clear()
	steam_stats.clear()
	var data: Variant = SpritePackLoader.parse_json(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	if not data is Dictionary:
		Log.error("Could not read the achievements in %s" % path)
		return
	var seen_ids := {}
	var entries: Variant = (data as Dictionary).get("achievements")
	for entry: Variant in (entries if entries is Array else []):
		if not entry is Dictionary:
			continue
		var e: Dictionary = entry
		var d := Definition.new()
		d.id = str(e.get("id", "")).strip_edges()
		d.stat = str(e.get("stat", "")).strip_edges()
		if d.id == "" or d.stat == "" or seen_ids.has(d.id):
			Log.error("%s: an achievement needs an id of its own and a stat (%s)" % [path, e])
			continue
		seen_ids[d.id] = true
		d.name = str(e.get("name", d.id))
		d.description = str(e.get("description", ""))
		var goal: Variant = e.get("goal", 1)
		d.goal = maxi(1, int(goal) if (goal is int or goal is float) else 1)
		d.hidden = e.get("hidden") == true
		d.steam_only = e.get("steam_only") == true
		var needs: Variant = e.get("feature")
		for id: Variant in (needs if needs is Array else [needs] if needs is String else []):
			if Features.find(str(id)) == null:
				Log.error("%s: %s asks for a feature there is none of: %s" % [path, d.id, id])
			d.features.append(str(id))
		definitions.append(d)
	var stats: Variant = (data as Dictionary).get("stats")
	for stat: Variant in (stats if stats is Array else []):
		if stat is String and not steam_stats.has(stat):
			steam_stats.append(stat)


# ---- What happened ---------------------------------------------------------------------------

## Adds [param amount] to the counter [param stat].
func add(stat: String, amount: int = 1) -> void:
	if not enabled or amount <= 0:
		return
	_record(stat, value(stat) + amount)


## Raises the counter [param stat] to [param reached], if it is higher (for "the most mates at once").
func at_least(stat: String, reached: int) -> void:
	if enabled and reached > value(stat):
		_record(stat, reached)


## Counts [param key] once in the counter [param stat], however often it is seen (for "different
## dance moves seen").
func saw(stat: String, key: String) -> void:
	if not enabled or key == "":
		return
	var keys: Dictionary = _seen.get(stat, {})
	if keys.has(key):
		return
	keys[key] = true
	_seen[stat] = keys
	# Never below a count taken from Steam (things seen on another computer, which this one has
	# no list of; see sync_with_steam), so a new one here never lowers the count there.
	_record(stat, maxi(value(stat), keys.size()))


## The counter [param stat] (0 if it has never counted anything).
func value(stat: String) -> int:
	return int(_stats.get(stat, 0))


func _record(stat: String, new_value: int) -> void:
	_stats[stat] = new_value
	_dirty = true
	if steam != null and steam_stats.has(stat):
		steam.set_stat(stat, new_value)
	for d in definitions:
		if d.stat == stat and new_value >= d.goal and not is_unlocked(d.id):
			if (d.steam_only and not on_steam()) or not d.in_build():
				continue
			_unlock(d)


func _unlock(d: Definition) -> void:
	_unlocked[d.id] = int(Time.get_unix_time_from_system())
	_dirty = true
	Log.info("Achievement unlocked: %s (%s)" % [d.name, d.id])
	if steam != null:
		steam.unlock(d.id)
	save()
	unlocked.emit(d)


# ---- Reading them ------------------------------------------------------------------------

## True if the achievement [param id] is unlocked.
func is_unlocked(id: String) -> bool:
	return _unlocked.has(id)


## The achievements this build can give, in order: without Steam, the Steam-only ones are left out,
## and so are the ones about a feature the build leaves out ([method Definition.in_build]) or this
## computer cannot do ([method Definition.works_here]), unless one of those was had already (on
## another computer, through Steam).
func shown() -> Array[Definition]:
	var list: Array[Definition] = []
	for d in definitions:
		if (not d.steam_only or on_steam()) and d.in_build() and (d.works_here() or is_unlocked(d.id)):
			list.append(d)
	return list


## How many of [method shown] are unlocked.
func unlocked_count() -> int:
	var count := 0
	for d in shown():
		if is_unlocked(d.id):
			count += 1
	return count


## How far [param d] has got, from 0 to 1.
func progress(d: Definition) -> float:
	return 1.0 if is_unlocked(d.id) else clampf(float(value(d.stat)) / d.goal, 0.0, 1.0)


## True when achievements also go to Steam.
func on_steam() -> bool:
	return steam != null and steam.running


# ---- Steam ----------------------------------------------------------------------------------

## Brings this computer and Steam into line, once Steam has started: achievements unlocked here
## (perhaps before the game was on Steam) are sent there, ones unlocked on another computer are
## marked here too, and each Steam stat ends up at the higher of the two counts.
func sync_with_steam(service: SteamService) -> void:
	steam = service
	if not on_steam() or not enabled:
		return
	for d in definitions:
		if not d.in_build():
			continue  # (one about a feature this build leaves out is left alone on Steam too)
		if is_unlocked(d.id):
			steam.unlock(d.id)
		elif steam.has_achievement(d.id):
			_unlocked[d.id] = int(Time.get_unix_time_from_system())
			_dirty = true
	# A counter Steam has higher (played on another computer) is taken from Steam.
	for stat in steam_stats:
		var remote := steam.get_stat(stat)
		if remote > value(stat):
			_record(stat, remote)  # (which also unlocks what that count reaches)
		else:
			steam.set_stat(stat, value(stat))
	# Ones that only Steam could give may be due now.
	for d in definitions:
		if d.steam_only and d.in_build() and not is_unlocked(d.id) and value(d.stat) >= d.goal:
			_unlock(d)
	save()


# ---- Saving -----------------------------------------------------------------------------------

## Writes the progress to disk, if anything changed. Returns "" or what went wrong.
func save() -> String:
	if not persist or not enabled or not _dirty:
		return ""
	var problem := BuddyConfig.write_json(save_path, to_dict())
	if problem == "":
		_dirty = false
	return problem


## The progress, in the form it is saved in.
func to_dict() -> Dictionary:
	var seen := {}
	for stat: String in _seen.keys():
		seen[stat] = (_seen[stat] as Dictionary).keys()
	return {"stats": _stats.duplicate(), "seen": seen, "unlocked": _unlocked.duplicate()}


## Reads progress saved by [method to_dict]. Anything of the wrong type is skipped.
func from_dict(data: Dictionary) -> void:
	var stats: Variant = data.get("stats")
	if stats is Dictionary:
		for stat: Variant in stats.keys():
			var n: Variant = stats[stat]
			if stat is String and (n is int or n is float) and n >= 0:
				_stats[stat] = int(n)
	var seen: Variant = data.get("seen")
	if seen is Dictionary:
		for stat: Variant in seen.keys():
			if stat is String and seen[stat] is Array:
				var keys := {}
				for key: Variant in seen[stat]:
					if key is String:
						keys[key] = true
				_seen[stat] = keys
				_stats[stat] = maxi(int(_stats.get(stat, 0)), keys.size())
	var done: Variant = data.get("unlocked")
	if done is Dictionary:
		for id: Variant in done.keys():
			if id is String:
				_unlocked[id] = int(done[id]) if (done[id] is int or done[id] is float) else 0
