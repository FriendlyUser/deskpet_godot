class_name Log
## A tiny logger. Messages go to the Godot output panel and, for errors, also to
## [code]user://buddy-studio-desktop.log[/code] so a user can send it to you when something goes wrong.
##
## Where is [code]user://[/code]? Because the project sets a custom user folder named
## "Buddy Studio Desktop", it is:
## [br]- Windows: [code]%APPDATA%\Buddy Studio Desktop[/code]
## [br]- macOS: [code]~/Library/Application Support/Buddy Studio Desktop[/code]
## [br]- Linux: [code]~/.local/share/Buddy Studio Desktop[/code]

const FILE_PATH := "user://buddy-studio-desktop.log"
const MAX_BYTES := 512 * 1024

## When true, [method info] messages are printed too (start with [code]--verbose[/code]).
static var verbose := false

# Errors can be reported from background threads (while pictures are being decoded), so
# writing to the file is done one thread at a time.
static var _mutex := Mutex.new()


## A detail that is only interesting while debugging. Printed with [code]--verbose[/code].
static func info(message: String) -> void:
	if verbose:
		print(message)


## Something went wrong. Printed, and written to the log file.
static func error(message: String) -> void:
	var line := "[%s] %s" % [Time.get_datetime_string_from_system(false, true), message]
	printerr(line)
	# Logging must never take the app down, so every step here is allowed to fail quietly.
	_mutex.lock()
	var existing := ""
	if FileAccess.file_exists(FILE_PATH):
		var old := FileAccess.open(FILE_PATH, FileAccess.READ)
		if old != null:
			if old.get_length() <= MAX_BYTES:
				existing = old.get_as_text()
			old.close()
	var file := FileAccess.open(FILE_PATH, FileAccess.WRITE)
	if file != null:
		file.store_string(existing + line + "\n")
		file.close()
	_mutex.unlock()
