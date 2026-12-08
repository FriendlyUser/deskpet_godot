class_name Features
## THE FEATURE SWITCHES: one list of the parts of the app that a build can leave out, and that a
## player can switch off, and the one place the rest of the app asks about them.
##
## [b]Two layers.[/b]
## [br]1. [b]The build[/b] (the game maker): can the feature be in this build at all? Set in
##   [code]config/buddy_config.json[/code], in its [code]"features"[/code] object
##   ([code]"feeding": false[/code]), and from CI for store builds (the repository variable
##   STEAM_FEATURES_OFF, see .github/workflows/build.yml). Ask with [method in_build].
## [br]2. [b]The player[/b]: a feature with a [member Feature.player_switch] has a switch of the
##   same name in [AppSettings], shown on the Settings page only while the build has the feature.
##   Ask with [method on], which is true only when both layers say yes.
## [br]A feature that is not in the build leaves no trace: no menu item, no gesture, no Settings
## row, no help text (see [method filter_help]) and no achievement (see [Achievements]).
## [br][b]The computer[/b] has a say too, for a feature that needs what only some systems have:
## perching needs the other programs' windows, which can be seen only on Windows and on Linux under
## X11 ([method works_here]). Where it cannot work, the help and the achievements say nothing of it
## either, as if the build left it out, and its Settings switch is not shown. Sounds are the same:
## they need a way to play one, which a web page has not ([method Sounds.can_play]).
##
## [b]Unlocks.[/b] Instead of true or false, a feature in the [code]"features"[/code] object can
## be given a string [code]"<unlocker>:<value>"[/code] (the older switches, with a
## [member Feature.config_key], take only true or false: a rule there leaves them out). The feature is then in the build only while
## the unlocker named says yes for that value. One unlocker comes with the app:
## [code]"steam_dlc:<DLC App ID>"[/code], true while the player owns and has installed that DLC on
## Steam (always false without Steam). Others can be added from code with [method add_unlocker],
## before the menus are first built; nothing here sells anything. An unlocker that is not known
## says no, so a feature is never given away by mistake.
##
## [b]Adding a feature.[/b] Add a line to [constant LIST]; give it a default in
## config/buddy_config.json (the tests check that file lists every feature); ask
## [method on] or [method in_build] wherever it shows; and wrap its help in
## [code]@if <id>[/code] ... [code]@end[/code] (see [method filter_help]).

## One switchable part of the app.
class Feature:
	## Its name: the key in buddy_config.json's "features" object, and in the help's @if lines.
	var id := ""
	## For the switches that were in buddy_config.json before this list (such as
	## [code]"allow_api_keys"[/code]): the setting in [BuddyConfig] that says whether the build has
	## it. Empty for features in the "features" object.
	var config_key := ""
	## The switch in [AppSettings] that lets the player switch it off ("" when they cannot).
	var player_switch := ""
	## The label of that switch on the Settings page (a key in [Labels]).
	var label_key := ""
	## What it is, for game makers (docs/CUSTOMIZING.md says the same).
	var description := ""


## Every feature: [id, setting in BuddyConfig ("" = in the "features" object), the player's switch
## in AppSettings ("" = none), its label on the Settings page, what it is].
const LIST := [
	["petting", "", "petting", "settings.petting",
		"Petting: stroke a mate to and fro with the pointer (or roll the mouse wheel over it), or choose Pet in its menu."],
	["feeding", "", "feeding", "settings.feeding",
		"Treats: Give a treat in a mate's menu, or a middle-click on it. The mate eats it."],
	["moods", "", "moods", "settings.moods",
		"Moods: a mate is full up for a while after three treats, and gets dizzy when poked again and again."],
	["stick", "", "stick", "settings.stick",
		"A stick: Poke with a stick in a mate's menu. A stick comes in from one side and pokes the mate a few times."],
	["bed", "", "bed", "settings.bed",
		"A bed: Go to bed in a mate's menu. A bed springs up under the mate, which sleeps in it, tucked in, until it is clicked."],
	["trampoline", "", "trampoline", "settings.trampoline",
		"A trampoline: Bounce on the trampoline in a mate's menu. One springs up under the mate, which bounces on it, with a somersault now and then."],
	["hats", "", "", "",
		"Hats: Hat in a mate's menu, and on the Settings page. Each mate can wear one of ten hats drawn in code (or none), on its head in every pose."],
	["colours", "", "", "",
		"Colour variants: Colour in a mate's menu, and on the Settings page. Each mate can be shown in one of seven colour variants (or its own colours); people keep their skin."],
	["break_reminders", "", "", "",
		"Break reminders: each buddy can remind the player to take a break (the menu item and the Settings card)."],
	["timers", "", "", "",
		"Timers: Timer in a mate's menu counts down above it and rings when the time is up; a focus session has stretches of focus and breaks (the menu, the Settings card and --timer)."],
	["reminders", "", "reminders", "settings.reminders",
		"Reminders and the calendar: reminders of the player's own (in so many minutes, or on a day at a time) and calendars (.ics files and web addresses); a mate holds up a note when one is due (the menu items, the Settings card and the Reminders window)."],
	["sounds", "", "sounds", "settings.sounds",
		"Sounds: a reminder, a timer that rings and a buddy calling a break each play a short sound. Four come with the app (a chime, an alarm, eating and a lullaby), and the player can add WAV, OGG and MP3 files of their own. The Settings page's Sounds card, the sound of each reminder and calendar, and Sounds in a mate's menu."],
	["hide_and_seek", "", "hide_and_seek", "settings.hide_and_seek",
		"Hide and seek: Play hide and seek in a mate's menu. It hides behind one of 3 to 6 bushes, and the player clicks the bush it is behind."],
	["hide_and_seek_mates", "", "hide_and_seek_mates", "settings.hide_and_seek_mates",
		"Hide and seek for two mates on one screen: one counts while the other hides, then it looks behind the bushes."],
	["racing", "", "racing", "settings.racing",
		"The mates' race: Race the mates in a mate's menu opens a window with an oval track, where the mates the player picks run a race."],
	["fishing", "", "fishing", "settings.fishing",
		"Fishing: Go fishing in a mate's menu. A pond appears beside it, and after a good while it reels in an old boot or a coin, which tumble onto the floor (a boot can be kicked, a coin picked up)."],
	["perching", "", "perching", "settings.perching",
		"Perching: the mates climb up onto other programs' windows now and then, walk, sit and nap on their title bars, and ride along when a window moves; a mate dropped on a title bar stands on it (Windows, and Linux under X11)."],
	["achievements", "achievements", "", "", "Achievements, kept on this computer and, on Steam, on Steam too."],
	["steam_workshop", "steam_workshop", "", "", "The Steam Workshop: subscribed buddies, and sharing from Buddy Studio."],
	["inbox", "inbox_enabled", "", "", "The inbox folder that adds the buddies dropped in it."],
	["dropped_files", "accept_dropped_files", "", "", "Pictures, GIFs, folders and ZIP files dropped on a mate become a buddy."],
	["api_keys", "allow_api_keys", "", "", "The player's own AI keys in Buddy Studio."],
]

## The unlocker that comes with the app (see "Unlocks" above).
const STEAM_DLC := "steam_dlc"

static var _features: Array[Feature] = []
static var _by_id := {}
# Unlockers added with add_unlocker: name -> Callable(value: String) -> bool.
static var _unlockers := {}
# Unlockers asked for that do not exist, already reported once.
static var _reported := {}


## Every feature, in the order of [constant LIST].
static func all() -> Array[Feature]:
	if _features.is_empty():
		for entry: Array in LIST:
			var f := Feature.new()
			f.id = entry[0]
			f.config_key = entry[1]
			f.player_switch = entry[2]
			f.label_key = entry[3]
			f.description = entry[4]
			_features.append(f)
			_by_id[f.id] = f
	return _features


## The feature [param id], or null if there is none by that name.
static func find(id: String) -> Feature:
	all()
	return _by_id.get(id)


## The features kept in buddy_config.json's "features" object, each as it is out of the box
## (true): what [BuddyConfig] starts from.
static func defaults() -> Dictionary:
	var out := {}
	for f in all():
		if f.config_key == "":
			out[f.id] = true
	return out


## True if a value read from buddy_config.json's "features" object can be used: true, false or
## "<unlocker>:<value>".
static func is_valid_value(value: Variant) -> bool:
	if value is bool:
		return true
	if not value is String:
		return false
	var text := (value as String).strip_edges()
	var colon := text.find(":")
	return colon > 0 and colon < text.length() - 1


## True if this build has the feature [param id] (the game maker's layer). An unknown feature is
## never in the build.
static func in_build(id: String, config: BuddyConfig = null) -> bool:
	var f := find(id)
	if f == null:
		return false
	var settings := config if config != null else BuddyConfig.current()
	if f.config_key != "":
		return bool(settings.get(f.config_key))
	var value: Variant = settings.features.get(id, true)
	if value is bool:
		return value
	return unlocked(str(value))


## True if this build leaves the feature [param id] out for good: switched off in it, or not a
## feature at all. One that waits for an unlock is not left out, as it may be unlocked while the app
## runs. Unlike [method in_build] it asks no unlocker (Steam, say), so it can be asked where none
## may be: as a buddy's pictures are read on another thread ([SpritePackLoader]).
static func left_out(id: String, config: BuddyConfig = null) -> bool:
	var f := find(id)
	if f == null:
		return true
	var settings := config if config != null else BuddyConfig.current()
	if f.config_key != "":
		return not bool(settings.get(f.config_key))
	var value: Variant = settings.features.get(id, true)
	return value is bool and not value


## True if the feature [param id] is in the build and the player has not switched it off in
## [param settings] (both layers). Without [param settings], only the build is asked.
static func on(id: String, settings: AppSettings = null, config: BuddyConfig = null) -> bool:
	if not in_build(id, config):
		return false
	var f := find(id)
	if f.player_switch == "" or settings == null:
		return true
	return bool(settings.get(f.player_switch))


## True if this computer can do the feature [param id] at all, whatever the build and the player
## say. Perching needs the other programs' windows ([method DesktopInfo.can_see_windows]): not on a
## Mac, under Wayland, on a phone, on the web, or without a screen. Sounds need a way to play one
## ([method Sounds.can_play]): not on the web. Every other feature works wherever it is built in.
static func works_here(id: String) -> bool:
	if id == "perching":
		return DesktopInfo.can_see_windows()
	if id == "sounds":
		return Sounds.can_play()
	return true


## The features the player can switch on and off in this build, in order: the Settings page shows
## a switch for each.
static func player_switches(config: BuddyConfig = null) -> Array[Feature]:
	var out: Array[Feature] = []
	for f in all():
		if f.player_switch != "" and in_build(f.id, config):
			out.append(f)
	return out


# ---- Unlocks ----------------------------------------------------------------------------------

## Adds an unlocker called [param name]: a feature set to [code]"<name>:<value>"[/code] in
## buddy_config.json is in the build only while [code]check.call(value)[/code] returns true. It is
## asked each time the feature is (when a menu opens, say), so keep it quick. Adding one with the
## name of another replaces it; [constant STEAM_DLC] can be replaced too.
static func add_unlocker(name: String, check: Callable) -> void:
	_unlockers[name.strip_edges().to_lower()] = check


## Takes away the unlocker called [param name] (tests use this).
static func remove_unlocker(name: String) -> void:
	_unlockers.erase(name.strip_edges().to_lower())


## True if the unlock [param rule] ("<unlocker>:<value>") is met now. An unlocker that is not
## known says no (reported once in the log).
static func unlocked(rule: String) -> bool:
	var text := rule.strip_edges()
	var colon := text.find(":")
	if colon <= 0:
		return false
	var name := text.substr(0, colon).strip_edges().to_lower()
	var value := text.substr(colon + 1).strip_edges()
	if _unlockers.has(name):
		return bool((_unlockers[name] as Callable).call(value))
	if name == STEAM_DLC:
		return SteamService.current().owns_dlc(value.to_int())
	if not _reported.has(name):
		_reported[name] = true
		Log.error("No unlocker is called \"%s\", so the features that ask for it are left out (see Features)" % name)
	return false


# ---- Help ------------------------------------------------------------------------------------

## The help page [param text] with the parts for features this build leaves out (or this computer
## cannot do, see [method works_here]) taken away. A part is a run of lines between a line
## [code]@if <id>[/code] and a line [code]@end[/code]. With more than one id
## ([code]@if petting feeding[/code]) it is shown when the build has any of them;
## [code]@if not <id>[/code] is shown only when the build leaves that one out. Parts can be inside
## one another. The @ lines themselves are always taken out. An unknown id counts as left out.
static func filter_help(text: String, config: BuddyConfig = null) -> String:
	var out := PackedStringArray()
	var showing: Array[bool] = []  # one entry per @if we are inside: whether its lines are shown
	for line in text.split("\n"):
		var bare := line.strip_edges()
		if bare.begins_with("@if "):
			var words := bare.substr(4).strip_edges().split(" ", false)
			var shown := false
			if words.size() == 2 and words[0] == "not":
				shown = not (in_build(words[1], config) and works_here(words[1]))
			else:
				for id in words:
					shown = shown or (in_build(id, config) and works_here(id))
			showing.append(shown and (showing.is_empty() or showing[showing.size() - 1]))
			continue
		if bare == "@end":
			if not showing.is_empty():
				showing.pop_back()
			continue
		if showing.is_empty() or showing[showing.size() - 1]:
			out.append(line)
	return "\n".join(out)
