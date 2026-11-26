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


## Which provider writes text when both have a key ("gemini" or "anthropic").
static func text_provider() -> String:
	var chosen := str(_load().get_value("settings", "text_provider", GEMINI))
	if not has_key(chosen):
		for provider: String in PROVIDERS:
			if has_key(provider):
				return provider
	return chosen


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

## The password the file is encrypted with: made from this computer's id, so a copied file is
## useless elsewhere. (The web has no computer id; keys are a desktop feature.)
static func _password() -> String:
	var machine := "" if OS.has_feature("web") else OS.get_unique_id()
	return "deskdancer-ai-keys/" + machine


static func _load() -> ConfigFile:
	var config := ConfigFile.new()
	if FileAccess.file_exists(file_path) and config.load_encrypted_pass(file_path, _password()) != OK:
		# Made on another computer, or damaged: start afresh rather than fail.
		Log.error("Could not read the saved AI keys in %s; they need to be added again" % file_path)
		config = ConfigFile.new()
	return config


static func _save(config: ConfigFile) -> String:
	DirAccess.make_dir_recursive_absolute(file_path.get_base_dir())
	var error := config.save_encrypted_pass(file_path, _password())
	if error != OK:
		return "Could not save %s (%s)" % [file_path, error_string(error)]
	return ""
