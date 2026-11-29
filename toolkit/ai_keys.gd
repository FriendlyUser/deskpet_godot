class_name AiKeys
## Where a user's OWN AI keys are kept (Google Gemini and Anthropic Claude), and which models
## to use with them.
##
## [b]The toolkit never contains a key.[/b] There is deliberately no place to put one in the
## project, in config/, or in a build. A key only exists on the computer of the person who
## pasted it into Buddy Studio's "AI keys" tab (or set it as an environment variable), and is
## only ever sent to that provider, when that person presses a button that uses it.
##
## [b]Where it is kept.[/b] In [code]user://ai_keys.cfg[/code] (the app's user folder, see [Log]),
## encrypted with a password made from this computer's id, so the file is useless if copied to
## another computer and the key is not readable as plain text. That is protection against
## casual snooping and accidental sharing, not a password vault: anything that can run programs
## as this user could in principle read it. Keys are never written to logs, reports, buddy
## folders or exports.
##
## [b]Environment variables[/b] win over a saved key, which suits scripts and shared machines:
## [code]GEMINI_API_KEY[/code] (or [code]GOOGLE_API_KEY[/code]) and [code]ANTHROPIC_API_KEY[/code].
##
## [codeblock]
## if AiKeys.has_key(AiKeys.GEMINI):
##     var model := AiKeys.model(AiKeys.GEMINI, AiKeys.KIND_IMAGE)
## [/codeblock]

## The providers a key can be added for.
const GEMINI := "gemini"
const ANTHROPIC := "anthropic"
const PROVIDERS := [GEMINI, ANTHROPIC]

## What a model is used for.
const KIND_TEXT := "text"
const KIND_IMAGE := "image"

## The models used until the user picks others. Model names change as providers release new
## ones; every one can be changed in the AI keys tab. (Anthropic's models write text only, so
## only Gemini has an image model.)
const DEFAULT_MODELS := {
	"gemini/text": "gemini-4-hydrogen",
	"gemini/image": "gemini-nano-banana-2.1",
	"anthropic/text": "claude-sonnet-5-5",
}

## The models offered in the AI keys tab until the latest list has been fetched from the
## provider (see [method model_choices]), and whenever it cannot be: the built-in backup. The
## first of each list is the default above. Update these when providers release new models;
## the names come from each provider's own documentation.
const FALLBACK_MODELS := {
	"gemini/text": ["gemini-4-hydrogen", "gemini-4-argon", "gemini-4-neon", "gemini-4-carbon",
		"gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"],
	"gemini/image": ["gemini-nano-banana-2.1", "gemini-3.1-flash-lite-image", "gemini-3.1-flash-image",
		"gemini-3-pro-image", "gemini-2.5-flash-image"],
	"anthropic/text": ["claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5", "claude-fable-5-2"],
}

## Environment variables that can hold a key, checked in this order.
const ENVIRONMENT := {
	GEMINI: ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
	ANTHROPIC: ["ANTHROPIC_API_KEY"],
}

## Where to get a key, for the "Get a key" buttons.
const KEY_PAGES := {
	GEMINI: "https://aistudio.google.com/apikey",
	ANTHROPIC: "https://console.anthropic.com/settings/keys",
}

## The names people know the providers by.
const NAMES := {GEMINI: "Google Gemini", ANTHROPIC: "Anthropic Claude"}

## The file the keys and model choices are kept in. (Tests point it somewhere else.)
static var file_path := "user://ai_keys.cfg"


## The key to use for [param provider]: from an environment variable if one is set, otherwise
## the saved one, otherwise "".
static func get_key(provider: String) -> String:
	for variable: String in ENVIRONMENT.get(provider, []):
		var value := OS.get_environment(variable).strip_edges()
		if value != "":
			return value
	return str(_load().get_value("keys", provider, "")).strip_edges()


## True if there is a key for [param provider].
static func has_key(provider: String) -> bool:
	return get_key(provider) != ""


## Where the key for [param provider] comes from: the environment variable's name, "saved", or "".
static func key_source(provider: String) -> String:
	for variable: String in ENVIRONMENT.get(provider, []):
		if OS.get_environment(variable).strip_edges() != "":
			return variable
	return "saved" if str(_load().get_value("keys", provider, "")) != "" else ""


## Saves [param key] for [param provider] on this computer. Returns "" or what went wrong.
static func set_key(provider: String, key: String) -> String:
	if not PROVIDERS.has(provider):
		return "Unknown provider: %s" % provider
	var clean := key.strip_edges()
	if clean == "":
		return "Paste a key first."
	if clean.contains(" ") or clean.contains("\n"):
		return "That does not look like a key: keys have no spaces in them."
	var config := _load()
	config.set_value("keys", provider, clean)
	return _save(config)


## Forgets the saved key for [param provider]. (A key in an environment variable stays.)
static func remove_key(provider: String) -> String:
	var config := _load()
	if config.has_section_key("keys", provider):
		config.erase_section_key("keys", provider)
	return _save(config)


## The model to use for [param provider] and [param kind] (KIND_TEXT or KIND_IMAGE).
static func model(provider: String, kind: String) -> String:
	var fallback: String = DEFAULT_MODELS.get(provider + "/" + kind, "")
	var chosen := str(_load().get_value("models", provider + "/" + kind, "")).strip_edges()
	return chosen if chosen != "" else fallback


## Chooses the model for [param provider] and [param kind] ("" goes back to the default).
static func set_model(provider: String, kind: String, model_name: String) -> String:
	var config := _load()
	config.set_value("models", provider + "/" + kind, model_name.strip_edges())
	return _save(config)


## The models to offer for [param provider] and [param kind], recommended ones first: the list
## last fetched from the provider (see [method remember_models]), or the built-in
## [constant FALLBACK_MODELS] if none was. The model in use is always in the list.
static func model_choices(provider: String, kind: String) -> PackedStringArray:
	var key := provider + "/" + kind
	var choices := PackedStringArray()
	var fetched: Variant = _load().get_value("model_lists", key, [])
	if fetched is Array and not (fetched as Array).is_empty():
		for name: Variant in fetched:
			if name is String and not choices.has(name):
				choices.append(name)
	else:
		choices = PackedStringArray(FALLBACK_MODELS.get(key, []))
	var current := model(provider, kind)
	if current != "" and not choices.has(current):
		choices.insert(0, current)
	return choices


## Keeps the lists of models just fetched from [param provider] ([param lists]: kind -> names),
## with today's date. Returns "" or what went wrong.
static func remember_models(provider: String, lists: Dictionary) -> String:
	var config := _load()
	for kind: String in lists.keys():
		config.set_value("model_lists", provider + "/" + kind, Array(lists[kind]))
	config.set_value("model_lists", provider + "/fetched_at", int(Time.get_unix_time_from_system()))
	return _save(config)


## When the list of models was last fetched from [param provider] (seconds since 1970), or 0.
static func models_fetched_at(provider: String) -> int:
	return int(_load().get_value("model_lists", provider + "/fetched_at", 0))


## Which provider writes text when both have a key ("gemini" or "anthropic").
static func text_provider() -> String:
	var chosen := str(_load().get_value("settings", "text_provider", GEMINI))
	if not has_key(chosen):
		for provider: String in PROVIDERS:
			if has_key(provider):
				return provider
	return chosen


## Chooses which provider writes descriptions when both have a key ("gemini" or "anthropic").
static func set_text_provider(provider: String) -> String:
	var config := _load()
	config.set_value("settings", "text_provider", provider)
	return _save(config)


## [param key] with all but its last four characters hidden, for showing on screen.
static func masked(key: String) -> String:
	if key.length() <= 4:
		return "••••"
	return "••••••••" + key.right(4)


## [param text] with [param key] taken out, so a key can never end up in a message or a log.
static func scrub(text: String, key: String) -> String:
	if key.length() < 4:
		return text
	return text.replace(key, "••••")


# ---- The file --------------------------------------------------------------------------

## What the file's password starts with. The rest is this computer's id (see [method _password]).
const PASSWORD_PREFIX := "buddy-studio-desktop-ai-keys/"
## What it started with in earlier versions (the app was called DeskDancer up to 1.5.0). A file
## saved by one of those is still read, and gets today's password the next time it is saved.
const OLD_PASSWORD_PREFIXES := ["deskdancer-ai-keys/"]

# The file that could not be read, if one could not: it is copied aside before it is replaced.
static var _unreadable := ""


## The password the file is encrypted with: made from this computer's id, so a copied file is
## useless elsewhere. (The web has no computer id; keys are a desktop feature.)
static func _password(prefix: String = PASSWORD_PREFIX) -> String:
	var machine := "" if OS.has_feature("web") else OS.get_unique_id()
	return prefix + machine


static func _load() -> ConfigFile:
	if not FileAccess.file_exists(file_path):
		return ConfigFile.new()
	for prefix: String in [PASSWORD_PREFIX] + OLD_PASSWORD_PREFIXES:
		var config := ConfigFile.new()
		if config.load_encrypted_pass(file_path, _password(prefix)) == OK:
			return config
	# Made on another computer, or damaged: start afresh rather than fail. (Said once, not
	# every time a key is looked up.)
	if _unreadable != file_path:
		_unreadable = file_path
		Log.error("Could not read the saved AI keys in %s; they need to be added again" % file_path)
	return ConfigFile.new()


static func _save(config: ConfigFile) -> String:
	DirAccess.make_dir_recursive_absolute(file_path.get_base_dir())
	if _unreadable == file_path and FileAccess.file_exists(file_path):
		# Whatever is in the file that could not be read is kept, next to the new one.
		DirAccess.copy_absolute(file_path, file_path + ".unreadable")
	if config.get_sections().is_empty():
		# Nothing left to keep (the last key was removed): no file says the same, and Godot
		# reports an error of its own when it encrypts nothing at all.
		var removed := DirAccess.remove_absolute(file_path) if FileAccess.file_exists(file_path) else OK
		if removed != OK:
			return "Could not remove %s (%s)" % [file_path, error_string(removed)]
		_unreadable = ""
		return ""
	var error := config.save_encrypted_pass(file_path, _password())
	if error != OK:
		return "Could not save %s (%s)" % [file_path, error_string(error)]
	_unreadable = ""
	return ""
