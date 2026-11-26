class_name AiClient
extends Node
## Sends a request to Google Gemini or Anthropic Claude with the USER'S OWN key (see [AiKeys]).
##
## [b]Nothing here runs by itself.[/b] Buddy Studio only calls it when the user has added a key
## and pressed a button that says it uses it (after asking first), so the toolkit never spends
## anyone's money behind their back. Requests go straight from this computer to the provider;
## there is no server in between.
##
## What each provider is used for:
## [br]- [b]Text[/b] (both): turning a few words about a buddy into a clear description to draw from.
## [br]- [b]Pictures[/b] (Gemini only; Claude does not make pictures): a sprite sheet or a reference
##   sheet from one of [AiPrompt]'s prompts.
##
## Add it to the scene tree, then await its functions. Every function returns a Dictionary
## that has "error" (a plain-language message) when something went wrong.
## [codeblock]
## var client := AiClient.new()
## add_child(client)
## var reply := await client.write_text(AiKeys.ANTHROPIC, "Describe a cute ice cube mascot.")
## if reply.has("error"):
##     print(reply["error"])
## else:
##     print(reply["text"])
## [/codeblock]
## The request-building and reply-reading functions are static and need no network, which is
## how the automatic tests check them without a key.

const GEMINI_URL := "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
const ANTHROPIC_URL := "https://api.anthropic.com/v1/messages"
const ANTHROPIC_VERSION := "2023-06-01"
## Where each provider lists the models a key can use. Listing models is free.
const GEMINI_MODELS_URL := "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000"
const ANTHROPIC_MODELS_URL := "https://api.anthropic.com/v1/models?limit=1000"
## Gemini models that generateContent can call but that are not for text or pictures.
const GEMINI_OTHER := ["embedding", "tts", "live", "audio", "aqa"]
## The most Claude may write back. A description is a few sentences; the rest is room for a
## model that thinks before it answers, which counts towards the limit too.
const ANTHROPIC_MAX_TOKENS := 16000
## Seconds to wait for a reply. Pictures can take a while.
const TIMEOUT := 180.0
## The largest reply accepted, in bytes. A picture comes back as text and can be several
## megabytes; anything far beyond that is not an answer worth holding in memory.
const MAX_REPLY_BYTES := 64 * 1024 * 1024


## Asks [param provider] to write text for [param prompt]. Returns {"text"} or {"error"}.
func write_text(provider: String, prompt: String) -> Dictionary:
	var key := AiKeys.get_key(provider)
	if key == "":
		return {"error": "There is no %s key. Add yours in Buddy Studio > AI keys." % AiKeys.NAMES.get(provider, provider)}
	var request := build_text_request(provider, key, AiKeys.model(provider, AiKeys.KIND_TEXT), prompt)
	var reply := await _send(request)
	if reply.has("error"):
		return _scrubbed(reply, key)
	return _scrubbed(parse_text_reply(provider, reply["code"], reply["body"]), key)


## Asks Gemini to draw [param prompt]. Returns {"image": Image, "text"} or {"error"}.
func make_image(prompt: String) -> Dictionary:
	var key := AiKeys.get_key(AiKeys.GEMINI)
	if key == "":
		return {"error": "Pictures need a Google Gemini key. Add yours in Buddy Studio > AI keys."}
	var model := AiKeys.model(AiKeys.GEMINI, AiKeys.KIND_IMAGE)
	var reply := await _send(build_image_request(key, model, prompt, ["TEXT", "IMAGE"]))
	if not reply.has("error") and int(reply["code"]) == 400 and str(reply["body"]).to_lower().contains("modalit"):
		# Some picture models only answer with a picture; ask again for just that.
		reply = await _send(build_image_request(key, model, prompt, ["IMAGE"]))
	if reply.has("error"):
		return _scrubbed(reply, key)
	return _scrubbed(parse_image_reply(reply["code"], reply["body"]), key)


# ---- Building requests (no network) -------------------------------------------------------

## The request for a text answer: {"url", "headers", "body"}.
static func build_text_request(provider: String, key: String, model: String, prompt: String) -> Dictionary:
	if provider == AiKeys.ANTHROPIC:
		return {
			"url": ANTHROPIC_URL,
			"headers": PackedStringArray(["Content-Type: application/json", "x-api-key: " + key,
				"anthropic-version: " + ANTHROPIC_VERSION]),
			"body": JSON.stringify({
				"model": model,
				"max_tokens": ANTHROPIC_MAX_TOKENS,
				"messages": [{"role": "user", "content": prompt}],
			}),
		}
	return {
		"url": GEMINI_URL % model.uri_encode(),
		"headers": PackedStringArray(["Content-Type: application/json", "x-goog-api-key: " + key]),
		"body": JSON.stringify({"contents": [{"role": "user", "parts": [{"text": prompt}]}]}),
	}


## The request for a Gemini picture. [param modalities] is what the reply may hold.
static func build_image_request(key: String, model: String, prompt: String, modalities: Array) -> Dictionary:
	return {
		"url": GEMINI_URL % model.uri_encode(),
		"headers": PackedStringArray(["Content-Type: application/json", "x-goog-api-key: " + key]),
		"body": JSON.stringify({
			"contents": [{"role": "user", "parts": [{"text": prompt}]}],
			"generationConfig": {"responseModalities": modalities},
		}),
	}


# ---- Reading replies (no network) ------------------------------------------------------------

## The text in a reply: {"text"} or {"error"}.
static func parse_text_reply(provider: String, code: int, body: String) -> Dictionary:
	var data: Variant = JSON.parse_string(body)
	if code < 200 or code >= 300:
		return {"error": error_message(provider, code, data)}
	if not data is Dictionary:
		return {"error": "The reply could not be read."}
	var pieces := PackedStringArray()
	if provider == AiKeys.ANTHROPIC:
		# Claude can decline a request: the reply is then a success with nothing to use in it.
		if str((data as Dictionary).get("stop_reason", "")) == "refusal":
			return {"error": "%s declined this request. Try wording it differently." % AiKeys.NAMES[AiKeys.ANTHROPIC]}
		# Claude may think before answering; only the "text" blocks are the answer.
		for block: Variant in (data as Dictionary).get("content", []):
			if block is Dictionary and block.get("type") == "text":
				pieces.append(str(block.get("text", "")))
	else:
		for part: Dictionary in _gemini_parts(data):
			if part.has("text") and not part.get("thought", false):
				pieces.append(str(part["text"]))
	var text := "".join(pieces).strip_edges()
	if text == "":
		return {"error": _empty_reason(provider, data)}
	return {"text": text}


## The picture in a Gemini reply: {"image": Image, "text"} or {"error"}.
static func parse_image_reply(code: int, body: String) -> Dictionary:
	var data: Variant = JSON.parse_string(body)
	if code < 200 or code >= 300:
		return {"error": error_message(AiKeys.GEMINI, code, data)}
	if not data is Dictionary:
		return {"error": "The reply could not be read."}
	var image: Image = null
	var texts := PackedStringArray()
	for part: Dictionary in _gemini_parts(data):
		if part.get("thought", false):
			continue  # a draft from the model's thinking, not the answer
		var inline: Variant = part.get("inlineData", part.get("inline_data"))
		if inline is Dictionary:
			var decoded := _decode_picture(str(inline.get("mimeType", inline.get("mime_type", ""))), str(inline.get("data", "")))
			if decoded != null:
				image = decoded  # the last picture is the finished one
		elif part.has("text"):
			texts.append(str(part["text"]))
	if image == null:
		var said := " It said: " + " ".join(texts).strip_edges().left(300) if not texts.is_empty() else ""
		return {"error": _empty_reason(AiKeys.GEMINI, data) + said}
	return {"image": image, "text": " ".join(texts).strip_edges()}


## A plain-language explanation of an error reply.
static func error_message(provider: String, code: int, data: Variant) -> String:
	var detail := ""
	if data is Dictionary and (data as Dictionary).get("error") is Dictionary:
		detail = str(data["error"].get("message", ""))
	var who: String = AiKeys.NAMES.get(provider, provider)
	var reason: String
	# Gemini answers a bad key with error 400 rather than 401, so the message is checked too.
	if code == 400 and (detail.to_lower().contains("api key") or detail.contains("API_KEY_INVALID")):
		code = 401
	match code:
		400:
			reason = "%s could not use the request." % who
		401, 403:
			reason = "%s refused the key. Check it in Buddy Studio > AI keys." % who
		404:
			reason = "%s does not know that model. Check the model name in Buddy Studio > AI keys." % who
		429:
			reason = "%s says there have been too many requests, or the account is out of credit." % who
		_:
			reason = "%s is not answering properly right now (error %d). Try again in a moment." % [who, code] if code >= 500 \
					else "%s answered with error %d." % [who, code]
	return reason + (" (" + detail.left(400) + ")" if detail != "" else "")


static func _gemini_parts(data: Dictionary) -> Array[Dictionary]:
	var parts: Array[Dictionary] = []
	var candidates: Variant = data.get("candidates")
	if candidates is Array and not (candidates as Array).is_empty() and candidates[0] is Dictionary:
		var content: Variant = candidates[0].get("content")
		if content is Dictionary and content.get("parts") is Array:
			for part: Variant in content["parts"]:
				if part is Dictionary:
					parts.append(part)
	return parts


## Why a successful reply had nothing in it (usually a safety block).
static func _empty_reason(provider: String, data: Variant) -> String:
	if data is Dictionary:
		var feedback: Variant = data.get("promptFeedback")
		if feedback is Dictionary and feedback.get("blockReason"):
			return "The request was blocked (%s). Try wording it differently." % feedback["blockReason"]
		var candidates: Variant = data.get("candidates")
		if candidates is Array and not (candidates as Array).is_empty() and candidates[0] is Dictionary:
			var finish := str(candidates[0].get("finishReason", ""))
			if finish != "" and finish != "STOP":
				return "Nothing came back (%s). Try wording it differently." % finish
		if str(data.get("stop_reason", "")) == "max_tokens":
			return "The answer was cut short before any text came back."
	return "%s sent back nothing usable." % AiKeys.NAMES.get(provider, provider)


static func _decode_picture(mime: String, base64: String) -> Image:
	if base64 == "":
		return null
	var bytes := Marshalls.base64_to_raw(base64)
	var image := Image.new()
	var error: Error
	match mime.to_lower():
		"image/jpeg", "image/jpg":
			error = image.load_jpg_from_buffer(bytes)
		"image/webp":
			error = image.load_webp_from_buffer(bytes)
		_:
			error = image.load_png_from_buffer(bytes)
	if error != OK or image.is_empty():
		return null
	image.convert(Image.FORMAT_RGBA8)
	return image


# ---- Sending -----------------------------------------------------------------------------------

## Asks [param provider] which models the user's key can use, so the AI keys tab can offer the
## latest. Returns {kind: PackedStringArray} ("text", and for Gemini "image") or {"error"}.
## Listing models costs nothing; the AI keys tab only does it when the user saves a key or
## presses "Refresh the list".
func list_models(provider: String) -> Dictionary:
	var key := AiKeys.get_key(provider)
	if key == "":
		return {"error": "There is no %s key." % AiKeys.NAMES.get(provider, provider)}
	var reply := await _send(build_models_request(provider, key))
	if reply.has("error"):
		return _scrubbed(reply, key)
	# (Only a message is scrubbed: the lists of models are kept as the lists they are.)
	return _scrubbed(parse_models_reply(provider, reply["code"], reply["body"]), key)


## The request for the list of models: {"url", "headers", "method"}.
static func build_models_request(provider: String, key: String) -> Dictionary:
	if provider == AiKeys.ANTHROPIC:
		return {"url": ANTHROPIC_MODELS_URL, "method": HTTPClient.METHOD_GET, "body": "",
			"headers": PackedStringArray(["x-api-key: " + key, "anthropic-version: " + ANTHROPIC_VERSION])}
	return {"url": GEMINI_MODELS_URL, "method": HTTPClient.METHOD_GET, "body": "",
		"headers": PackedStringArray(["x-goog-api-key: " + key])}


## The models in a reply to [method build_models_request], sorted for a dropdown: the built-in
## recommended ones (in [constant AiKeys.FALLBACK_MODELS]) first, in their order, then the rest
## newest first. Returns {kind: PackedStringArray} or {"error"}.
static func parse_models_reply(provider: String, code: int, body: String) -> Dictionary:
	var data: Variant = JSON.parse_string(body)
	if code < 200 or code >= 300:
		return {"error": error_message(provider, code, data)}
	if not data is Dictionary:
		return {"error": "The list of models could not be read."}
	var found := {}  # kind -> PackedStringArray
	if provider == AiKeys.ANTHROPIC:
		var names := PackedStringArray()
		for entry: Variant in _list_in(data, "data"):
			var id := _model_id(entry, "id")
			if id != "" and not names.has(id):
				names.append(id)  # Anthropic lists the newest first already
		found[AiKeys.KIND_TEXT] = names
	else:
		var text := PackedStringArray()
		var image := PackedStringArray()
		for entry: Variant in _list_in(data, "models"):
			# "models/gemini-4-hydrogen" is called as "gemini-4-hydrogen".
			var id := _model_id(entry, "name").trim_prefix("models/")
			var methods: Variant = entry.get("supportedGenerationMethods", []) if entry is Dictionary else []
			if id == "" or not (methods is Array and (methods as Array).has("generateContent")):
				continue
			var other := false
			for word: String in GEMINI_OTHER:
				other = other or id.contains(word)
			if other:
				continue
			var is_image := id.contains("image") or id.contains("nano-banana")
			var into := image if is_image else text
			if not into.has(id):
				into.append(id)
		found[AiKeys.KIND_TEXT] = text
		found[AiKeys.KIND_IMAGE] = image
	var total := 0
	for kind: String in found.keys():
		var recommended: Array = AiKeys.FALLBACK_MODELS.get(provider + "/" + kind, [])
		found[kind] = _recommended_first(found[kind], recommended, provider == AiKeys.GEMINI)
		total += (found[kind] as PackedStringArray).size()
	if total == 0:
		return {"error": "%s listed no models this app can use." % AiKeys.NAMES.get(provider, provider)}
	return found


## [param names] with those in [param recommended] first (in that order), then the rest;
## with [param newest_first], the rest sorted so higher version numbers come first.
static func _recommended_first(names: PackedStringArray, recommended: Array, newest_first: bool) -> PackedStringArray:
	var out := PackedStringArray()
	for model_name: String in recommended:
		if names.has(model_name):
			out.append(model_name)
	var rest: Array = []
	for model_name in names:
		if not out.has(model_name):
			rest.append(model_name)
	if newest_first:
		rest.sort_custom(func(a: String, b: String) -> bool: return a.naturalnocasecmp_to(b) > 0)
	out.append_array(PackedStringArray(rest))
	return out


## Sends a request and waits for the reply: {"code", "body"} or {"error"}.
func _send(request: Dictionary) -> Dictionary:
	var http := HTTPRequest.new()
	http.timeout = TIMEOUT
	# The key travels in a header, and a redirect would carry the header along to wherever it
	# points. Neither provider redirects these addresses, so none is followed.
	http.max_redirects = 0
	http.body_size_limit = MAX_REPLY_BYTES
	add_child(http)
	var started := http.request(request["url"], request["headers"], request.get("method", HTTPClient.METHOD_POST), request["body"])
	if started != OK:
		http.queue_free()
		return {"error": "The request could not be sent (%s)." % error_string(started)}
	var result: Array = await http.request_completed  # [result, response code, headers, body]
	http.queue_free()
	if result[0] != HTTPRequest.RESULT_SUCCESS:
		return {"error": _connection_problem(result[0])}
	return {"code": int(result[1]), "body": (result[3] as PackedByteArray).get_string_from_utf8()}


static func _connection_problem(result: int) -> String:
	match result:
		HTTPRequest.RESULT_TIMEOUT:
			return "No reply within %d seconds. Try again." % int(TIMEOUT)
		HTTPRequest.RESULT_CANT_RESOLVE, HTTPRequest.RESULT_CANT_CONNECT, HTTPRequest.RESULT_CONNECTION_ERROR:
			return "Could not reach the provider. Check the internet connection."
		HTTPRequest.RESULT_TLS_HANDSHAKE_ERROR:
			return "A secure connection could not be made. Check the computer's date and time."
		HTTPRequest.RESULT_BODY_SIZE_LIMIT_EXCEEDED:
			return "The reply was too large to accept."
		HTTPRequest.RESULT_REDIRECT_LIMIT_REACHED:
			return "The provider sent the request somewhere else, which this app does not follow."
	return "The request failed (code %d)." % result


## [param reply] with the key taken out of any message, just in case a provider echoes it.
## Only text is touched: a reply's other values (a picture, the lists of models, which are
## filed under "text" and "image" too) are passed on as they are.
static func _scrubbed(reply: Dictionary, key: String) -> Dictionary:
	for part: String in ["error", "text"]:
		if reply.get(part) is String:
			reply[part] = AiKeys.scrub(reply[part], key)
	return reply


## The list called [param name] in a reply, or an empty one if the reply has none there.
static func _list_in(data: Variant, name: String) -> Array:
	var list: Variant = (data as Dictionary).get(name) if data is Dictionary else null
	return list if list is Array else []


## The model's name in one entry of a list of models, or "" if the entry has none.
static func _model_id(entry: Variant, field: String) -> String:
	if entry is Dictionary and (entry as Dictionary).get(field) is String:
		return (entry[field] as String).strip_edges()
	return ""
