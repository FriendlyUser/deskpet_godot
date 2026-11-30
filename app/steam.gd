class_name SteamService
extends Node
## Steam, when the app runs on Steam: achievements and stats, what the player is doing (rich
## presence, shown to their friends), and the Steam Workshop (buddies shared by other players,
## and sharing your own). See docs/STEAM.md for setting a game up on Steam.
##
## [b]Steam is optional.[/b] Everything here goes through the GodotSteam add-on
## ([code]addons/godotsteam[/code], put there by [code]tools/steam/get_godotsteam.sh[/code]),
## looked up by name while the app runs, so the project would still open, run and pass its
## tests without it. Nothing happens (and every call is safe) unless all of these are true:
## [br]- the add-on is in the build (it registers an engine singleton called "Steam"),
## [br]- [code]steam_app_id[/code] in config/buddy_config.json is the game's App ID,
## [br]- Steam is running and the player owns the game.
## [br][member status] says which one is missing; it is also in the log.
##
## [b]Which GodotSteam.[/b] The project ships GodotSteam 4.24 (GDExtension "4.4+", Steamworks
## SDK 1.65), and the tests check that it has every method and signal used here, taking the
## number of arguments given. Calls are made by name, and the arguments of the start-up call
## are matched by their names, so older versions (whose first argument was "retrieve_stats")
## work too. Signal handlers take any number of arguments, so a version that adds one to a
## signal does not break them. Nothing is asked of Steam before it has started: GodotSteam
## reports an error for every call made then.
##
## [b]Workshop items[/b] are other players' buddies. Steam downloads the ones the player
## subscribed to; [method workshop_buddies] lists their folders, and [CharacterLibrary] shows
## them next to the bundled ones, read-only. They are pictures and a character.json only: like
## every buddy outside the project, nothing in them is ever run as code.

## Steam told us something about the Workshop changed: an item finished downloading, or the
## player subscribed or unsubscribed. The app looks for characters again.
signal workshop_changed
## How a Workshop upload is going: [param fraction] from 0 to 1 (-1 while Steam has not said),
## and a few words on what it is doing.
signal upload_progress(fraction: float, what: String)
## A Workshop upload finished. [param file_id] is the item's id on Steam (0 if it was never
## made); [param needs_agreement] is true when the player still has to accept the Workshop
## legal agreement before others can see it (see [method open_workshop_item]).
signal upload_finished(ok: bool, message: String, file_id: int, needs_agreement: bool)

## The values below are Steamworks' own (from its headers), the same in every GodotSteam version.
## EResult: success.
const RESULT_OK := 1
## ESteamAPIInitResult: started (what steamInitEx answers).
const INIT_OK := 0
## What GodotSteam's steamInit answered for "started" before version 4.14 (it now says true).
const OLD_INIT_OK := 1
## EWorkshopFileType: an item anyone can subscribe to.
const FILE_TYPE_COMMUNITY := 0
## ERemoteStoragePublishedFileVisibility, in the order the upload dialog offers them.
const VISIBILITY_PUBLIC := 0
const VISIBILITY_FRIENDS := 1
const VISIBILITY_PRIVATE := 2
const VISIBILITY_UNLISTED := 3
## EItemState flags.
const ITEM_SUBSCRIBED := 1
const ITEM_INSTALLED := 4
const ITEM_NEEDS_UPDATE := 8
const ITEM_DOWNLOADING := 16
## A Workshop buddy's character id is this, then the item's number ("workshop-3141592653").
const WORKSHOP_PREFIX := "workshop-"
## Where uploads remember which Workshop item each buddy folder became, so sharing it again
## updates that item instead of making a new one.
static var uploads_file := "user://workshop_uploads.json"
## How long to wait between sending stats to Steam (Steam limits how often that may happen).
const STORE_EVERY_SECONDS := 300.0

## True once Steam is running and started for this game.
var running := false
## The game's App ID (0 = not on Steam).
var app_id := 0
## Why Steam is not on, or "" when it is. Shown on the Settings page and in the log.
var status := "Steam was not started"

# The GodotSteam singleton (or, in the tests, a stand-in with the same methods and signals).
var _steam: Object
var _run_callbacks := true
# Achievements the app unlocked that Steam has not taken yet (its stats can arrive a moment
# after start-up). Tried again on every store.
var _pending: PackedStringArray = []
var _stats_changed := false
var _store_now := false
var _store_in := STORE_EVERY_SECONDS
var _presence: Dictionary = {}  # key -> value last sent
# The upload in progress: {"folder", "title", "description", "visibility", "note", "preview",
# "tags", "file_id", "handle", "stage"}; empty when there is none.
var _upload: Dictionary = {}

static var _current: SteamService = null


## The app's Steam (one that is switched off if the app has none, so callers never check for null).
## A switched-off one made here is held by nothing, so it is let go of as the program ends ([method
## let_go], when the scene tree's root leaves it), however the program was started: a job run from
## the command line (looking a buddy up by name asks for Workshop buddies), Buddy Studio or one of
## its tools on its own, or the tests. (Called on the main thread only, as everything that asks is.)
static func current() -> SteamService:
	if _current == null:
		_current = SteamService.new()
		var tree := Engine.get_main_loop() as SceneTree
		if tree != null and not tree.root.tree_exiting.is_connected(let_go):
			tree.root.tree_exiting.connect(let_go)
	return _current


## Makes [param service] the one [method current] returns (the app does this as it starts).
static func use(service: SteamService) -> void:
	_current = service


## Frees the switched-off Steam that [method current] made because none had been set up with
## [method use]. That one is a node nothing holds, which nothing else would free, so Godot would
## report it as leaked when it shuts down; [method current] has this done as the program ends, and
## it can be called sooner. One that has a parent (the app's own) goes with it and is left alone.
## Afterwards [method current] makes a new one if asked, never one freed here.
static func let_go() -> void:
	if not is_instance_valid(_current):
		_current = null  # (none, or one freed elsewhere)
	elif _current.get_parent() == null:
		_current.free()
		_current = null


## True when the GodotSteam add-on is in this build.
static func plugin_present() -> bool:
	return Engine.has_singleton("Steam")


## Starts Steam for the game [param id]. [param steam] is the GodotSteam singleton; leave it
## null to look it up (tests hand in a stand-in). Returns true if the app must quit at once
## because Steam is starting it again (it was not started by Steam, and
## [param restart_through_steam] is on), false otherwise, whether or not Steam could be started.
func start(id: int, restart_through_steam: bool = false, steam: Object = null) -> bool:
	app_id = id
	running = false
	if id <= 0:
		status = "No Steam App ID: set steam_app_id in config/buddy_config.json"
		return false
	if OS.has_feature("mobile") or OS.has_feature("web"):
		status = "Steam is only on computers"
		return false
	if steam == null:
		if not plugin_present():
			status = "The GodotSteam add-on is not in this build (see docs/STEAM.md)"
			Log.info("Steam: " + status)
			return false
		steam = Engine.get_singleton("Steam")
	_steam = steam

	# Started some other way (a double-click, "Start when I log in"): Steam starts the game
	# again itself, so achievements and the Workshop work and the playtime counts. Never from
	# the editor, and not with a steam_appid.txt beside the program (Steam's way of testing).
	if restart_through_steam and not OS.has_feature("editor") and _has("restartAppIfNecessary"):
		if bool(_call("restartAppIfNecessary", [id], false)):
			status = "Steam is starting the game again"
			Log.info("Steam: not started by Steam; asking Steam to start it")
			return true

	_run_callbacks = true
	var problem := _initialise(id)
	if problem != "":
		status = problem
		Log.info("Steam: " + problem)
		_steam = null
		return false
	running = true
	status = ""
	# Before Steamworks SDK 1.61 the player's stats had to be asked for; newer ones send them.
	if _has("requestCurrentStats"):
		_call("requestCurrentStats")
	_connect("item_installed", _on_workshop_item_changed)
	_connect("item_downloaded", _on_workshop_item_changed)
	_connect("item_created", _on_item_created)
	_connect("item_updated", _on_item_updated)
	Log.info("Steam: started for app %d" % id)
	return false


## Starts the Steamworks API, unless something (GodotSteam's own "initialize on startup"
## project setting) already did. Returns "" or what went wrong.
func _initialise(id: int) -> String:
	if _godotsteam_setting("initialize_on_startup") and _has("get_steam_init_result"):
		var early: Variant = _call("get_steam_init_result")
		if early is Dictionary and int((early as Dictionary).get("status", -1)) == INIT_OK:
			# Started as the program started; GodotSteam may also be running the callbacks.
			_run_callbacks = not _godotsteam_setting("embed_callbacks")
			return ""
	var method := "steamInitEx" if _has("steamInitEx") else "steamInit"
	if not _has(method):
		return "This GodotSteam has no steamInit"
	var args: Array = []
	for arg: Dictionary in _arguments(method):
		match str(arg.get("name", "")):
			"app_id":
				args.append(id)
			"retrieve_stats":
				args.append(true)
			"embed_callbacks":
				args.append(false)
			_:
				break  # anything else keeps its default
	# steamInitEx answers {"status", "verbal"}, status 0 meaning "started". steamInit answers
	# true or false (GodotSteam 4.14 and newer), or before that {"status": 1} for "started".
	var result: Variant = _call(method, args)
	var said := ""
	if result is Dictionary:
		said = str((result as Dictionary).get("verbal", ""))
		if int((result as Dictionary).get("status", -1)) == (INIT_OK if method == "steamInitEx" else OLD_INIT_OK):
			return ""
	elif result is bool and result:
		return ""
	return "Steam could not be started%s. Is Steam running, and is the game in this account's library?" \
			% (" (%s)" % said if said != "" else "")


## One of GodotSteam's own project settings: [code]steam/initialization/processes/<name>[/code]
## (or [code]steam/initialization/<name>[/code], in older versions). False when not set.
static func _godotsteam_setting(name: String) -> bool:
	for path in ["steam/initialization/processes/" + name, "steam/initialization/" + name]:
		if ProjectSettings.has_setting(path):
			return bool(ProjectSettings.get_setting(path))
	return false


func _process(delta: float) -> void:
	if not running:
		return
	if _run_callbacks:
		_call("run_callbacks")
	_store_in -= delta
	if _store_now or (_stats_changed and _store_in <= 0.0):
		store()
	if not _upload.is_empty() and _upload.get("stage", "") == "submitting":
		_report_upload_progress()


## Sends unlocked achievements and changed stats to Steam now (they are also sent every few
## minutes, and when the app quits).
func store() -> void:
	_store_now = false
	_store_in = STORE_EVERY_SECONDS
	if not running:
		return
	var still := PackedStringArray()
	for api_name in _pending:
		if not bool(_call("setAchievement", [api_name], false)):
			still.append(api_name)
	_pending = still
	_call("storeStats")
	_stats_changed = false


# ---- Achievements and stats ---------------------------------------------------------------

## Unlocks the achievement called [param api_name] (its "API name" in Steamworks) on Steam.
## Safe to call again for one that is unlocked already.
func unlock(api_name: String) -> void:
	if not running or api_name == "":
		return
	if not _pending.has(api_name):
		_pending.append(api_name)
	_store_now = true


## True if Steam says this player has the achievement [param api_name].
func has_achievement(api_name: String) -> bool:
	if not running:
		return false
	var answer: Variant = _call("getAchievement", [api_name], {})
	if answer is Dictionary:
		return bool((answer as Dictionary).get("ret", false)) and bool((answer as Dictionary).get("achieved", false))
	return answer is bool and answer


## Sets the whole-number stat [param api_name] (its "API name" in Steamworks). Stats are sent
## to Steam a few minutes later, or with the next achievement.
func set_stat(api_name: String, value: int) -> void:
	if not running or api_name == "":
		return
	var method := "setStatInt" if _has("setStatInt") else "setStat"
	if bool(_call(method, [api_name, value], false)):
		_stats_changed = true


## The whole-number stat [param api_name] as Steam has it (0 without Steam, or if it has none).
func get_stat(api_name: String) -> int:
	if not running or api_name == "":
		return 0
	var method := "getStatInt" if _has("getStatInt") else "getStat"
	return int(_call(method, [api_name], 0))


## True if the player owns the DLC with the App ID [param dlc_id] and has it installed (false
## without Steam). Asked by [Features] for a feature set to "steam_dlc:<App ID>". Only asks: the
## app sells nothing itself.
func owns_dlc(dlc_id: int) -> bool:
	if not running or dlc_id <= 0:
		return false
	return bool(_call("isDLCInstalled", [dlc_id], false))


## Shows Steam's progress popup for an achievement that is not unlocked yet ("47/100").
func show_progress(api_name: String, progress: int, goal: int) -> void:
	if running and _has("indicateAchievementProgress"):
		_call("indicateAchievementProgress", [api_name, progress, goal])


# ---- Rich presence -------------------------------------------------------------------------

## Tells the player's friends what they are doing: [param token] names one of the texts in the
## rich presence file uploaded to Steamworks (steam/rich_presence/english.vdf), without its
## "#", and [param values] fills in its %words%. Only what changed is sent.
func set_presence(token: String, values: Dictionary = {}) -> void:
	if not running:
		return
	var wanted := values.duplicate()
	wanted["steam_display"] = "#" + token
	for key: String in wanted.keys():
		var value := str(wanted[key])
		if _presence.get(key) != value:
			_presence[key] = value
			_call("setRichPresence", [key, value])


## The language the player has Steam show games in ("english", "schinese", "japanese"...), or
## "" when the app is not running on Steam. [method Labels.resolve] follows it when the user has
## not chosen a language.
func game_language() -> String:
	if not running:
		return ""
	return str(_call("getCurrentGameLanguage", [], ""))


# ---- The Workshop ----------------------------------------------------------------------

## The Workshop buddies this player subscribed to that Steam has downloaded: an Array of
## {"id": "workshop-<number>", "file_id": <number>, "folder": <full path>}. Empty without Steam.
## Asked afresh each time (it is a quick question to the Steam client), so a buddy the player
## unsubscribed from is gone at the next "Reload characters". Subscribed items Steam has not
## downloaded yet are asked for; [signal workshop_changed] says when they arrive.
func workshop_buddies() -> Array[Dictionary]:
	if not running:
		return []
	var found: Array[Dictionary] = []
	var subscribed: Variant = _call("getSubscribedItems", [], [])
	var ids: Array = []
	if subscribed is Array:
		ids = subscribed
	elif subscribed is PackedInt64Array or subscribed is PackedInt32Array:
		ids = Array(subscribed)
	for raw: Variant in ids:
		var file_id := int(raw)
		var state := int(_call("getItemState", [file_id], 0))
		if (state & ITEM_INSTALLED) == 0:
			if (state & ITEM_SUBSCRIBED) != 0 and (state & ITEM_DOWNLOADING) == 0:
				_call("downloadItem", [file_id, false])
			continue
		var info: Variant = _call("getItemInstallInfo", [file_id], {})
		if not info is Dictionary:
			continue
		var folder := str((info as Dictionary).get("folder", ""))
		if folder == "" or not DirAccess.dir_exists_absolute(folder):
			continue
		found.append({"id": WORKSHOP_PREFIX + str(file_id), "file_id": file_id, "folder": folder.replace("\\", "/")})
	return found


## True for the id of a buddy that came from the Workshop.
static func is_workshop_id(id: String) -> bool:
	return id.begins_with(WORKSHOP_PREFIX)


## Opens the Workshop page of item [param file_id] in Steam (in the overlay when it can), where
## its author accepts the Workshop agreement or changes it, and others rate and subscribe.
func open_workshop_item(file_id: int) -> void:
	open_steam_page("steam://url/CommunityFilePage/%d" % file_id)


## Opens this game's Workshop in Steam.
func open_workshop() -> void:
	open_steam_page("steam://url/SteamWorkshopPage/%d" % app_id)


## Opens a steam:// address in the Steam client.
func open_steam_page(address: String) -> void:
	OS.shell_open(address)


## The Workshop item [param folder] was shared as before (0 if never).
static func uploaded_id(folder: String) -> int:
	var known := BuddyConfig.read_json_object(uploads_file)
	return int(known.get(ProjectSettings.globalize_path(folder), 0))


static func _remember_upload(folder: String, file_id: int) -> void:
	var known := BuddyConfig.read_json_object(uploads_file)
	known[ProjectSettings.globalize_path(folder)] = file_id
	BuddyConfig.write_json(uploads_file, known)


## True while an upload is going on (only one at a time).
func uploading() -> bool:
	return not _upload.is_empty()


## Shares the buddy in [param content_folder] (a ready-to-send copy of it: see
## [method BuddyImporter.stage_for_workshop]) on the Workshop, or updates the item it was shared as
## before. [param source_folder] is the buddy's own folder, which the item is remembered by.
## [param preview] is a PNG or JPG under 1 MB. Progress and the outcome arrive as
## [signal upload_progress] and [signal upload_finished]. Returns "" or why it cannot start.
func upload(source_folder: String, content_folder: String, title: String, description: String,
		visibility: int, change_note: String, preview: String, tags: PackedStringArray) -> String:
	if not running:
		return status if status != "" else "Steam is not running"
	if uploading():
		return "Another buddy is being shared; wait for it to finish"
	if title.strip_edges() == "":
		return "The item needs a title"
	_upload = {
		"folder": source_folder, "content": ProjectSettings.globalize_path(content_folder),
		"title": title.strip_edges().left(128), "description": description.left(8000),
		"visibility": clampi(visibility, VISIBILITY_PUBLIC, VISIBILITY_UNLISTED), "note": change_note,
		"preview": ProjectSettings.globalize_path(preview) if preview != "" else "",
		"tags": tags, "file_id": uploaded_id(source_folder), "handle": 0, "stage": "",
	}
	if int(_upload["file_id"]) > 0:
		_submit()
	else:
		_upload["stage"] = "creating"
		upload_progress.emit(-1.0, "Making a new Workshop item...")
		_call("createItem", [app_id, FILE_TYPE_COMMUNITY])
	return ""


func _on_item_created(...args: Array) -> void:
	if _upload.get("stage", "") != "creating":
		return
	var result := int(args[0]) if args.size() > 0 else 0
	var file_id := int(args[1]) if args.size() > 1 else 0
	if result != RESULT_OK or file_id <= 0:
		_finish(false, "Steam could not make a Workshop item (error %d). Is the Workshop switched on for this game in Steamworks?" % result, 0, false)
		return
	_upload["file_id"] = file_id
	_remember_upload(str(_upload["folder"]), file_id)
	_submit()


## Fills in the item and sends it.
func _submit() -> void:
	var file_id := int(_upload["file_id"])
	var handle := int(_call("startItemUpdate", [app_id, file_id], 0))
	if handle == 0:
		_finish(false, "Steam would not start updating item %d. Was it deleted, or made by another account?" % file_id, file_id, false)
		return
	_upload["handle"] = handle
	_call("setItemTitle", [handle, _upload["title"]])
	_call("setItemDescription", [handle, _upload["description"]])
	_call("setItemVisibility", [handle, _upload["visibility"]])
	if not (_upload["tags"] as PackedStringArray).is_empty():
		_call("setItemTags", [handle, Array(_upload["tags"])])
	if not bool(_call("setItemContent", [handle, _upload["content"]], false)):
		_finish(false, "Steam could not read the buddy's files in %s" % _upload["content"], file_id, false)
		return
	if str(_upload["preview"]) != "":
		_call("setItemPreview", [handle, _upload["preview"]])
	_upload["stage"] = "submitting"
	upload_progress.emit(0.0, "Sending to the Workshop...")
	_call("submitItemUpdate", [handle, _upload["note"]])


func _report_upload_progress() -> void:
	var progress: Variant = _call("getItemUpdateProgress", [_upload["handle"]], {})
	if progress is Dictionary:
		var total := float((progress as Dictionary).get("total", 0))
		var done := float((progress as Dictionary).get("processed", 0))
		upload_progress.emit(done / total if total > 0.0 else -1.0, "Sending to the Workshop...")


func _on_item_updated(...args: Array) -> void:
	if _upload.get("stage", "") != "submitting":
		return
	var result := int(args[0]) if args.size() > 0 else 0
	var needs_agreement := bool(args[1]) if args.size() > 1 else false
	var file_id := int(_upload["file_id"])
	if result == RESULT_OK:
		_finish(true, "Shared on the Steam Workshop.", file_id, needs_agreement)
	else:
		_finish(false, "Steam did not take the update (error %d)." % result, file_id, needs_agreement)


func _finish(ok: bool, message: String, file_id: int, needs_agreement: bool) -> void:
	_upload = {}
	if ok:
		Log.info("Workshop: " + message)
	else:
		Log.error("Workshop: " + message)
	upload_finished.emit(ok, message, file_id, needs_agreement)


func _on_workshop_item_changed(..._args: Array) -> void:
	workshop_changed.emit()


# ---- Calling GodotSteam by name ------------------------------------------------------------

func _has(method: String) -> bool:
	return _steam != null and _steam.has_method(method)


func _call(method: String, args: Array = [], otherwise: Variant = null) -> Variant:
	if not _has(method):
		return otherwise
	return _steam.callv(method, args)


func _arguments(method: String) -> Array:
	for entry: Dictionary in _steam.get_method_list():
		if entry.get("name") == method:
			return entry.get("args", [])
	return []


func _connect(signal_name: String, handler: Callable) -> void:
	if _steam != null and _steam.has_signal(signal_name) and not _steam.is_connected(signal_name, handler):
		_steam.connect(signal_name, handler)


## Sends anything still waiting to Steam. Call as the app quits.
func shut_down() -> void:
	if running:
		store()
