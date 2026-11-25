class_name CommandLine
## Command-line options. Running with none just starts the mates.
##
## When running from the Godot editor or the [code]godot[/code] command, put the options
## after a lone [code]--[/code] so Godot does not try to read them itself:
## [codeblock]
## godot --path . -- --character remix --fresh
## [/codeblock]
## An exported game reads them directly: [code]DeskDancer.exe --character remix[/code].

const HELP_TEXT := """DeskDancer - a dancing desktop mate

Usage: DeskDancer [options]

  --character <id>            Start with this character (a folder name, such as kori or remix)
  --characters <folder>       Also look for character folders here
  --fresh                     Ignore saved settings for this run, and do not save any
  --verbose                   Print details while running
  --check-character <folder>  Check a character folder, print a report and quit
  --help                      Show this text and quit
"""

## The character to start with, or "" for the saved one.
var character := ""
## An extra folder to look for characters in, or "".
var characters_folder := ""
## A character folder to check (and then quit), or "".
var check_character := ""
var fresh := false
var verbose := false
var help := false


## Reads the options the app was started with.
static func parse_current() -> CommandLine:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		# An exported game passes its options without a "--" in front.
		args = OS.get_cmdline_args()
	return parse(args)


## Reads options from a list of words. Words it does not know are ignored, because Godot
## mixes its own options in with ours.
static func parse(args: PackedStringArray) -> CommandLine:
	var o := CommandLine.new()
	var i := 0
	while i < args.size():
		var word := args[i]
		var next := args[i + 1] if i + 1 < args.size() else ""
		match word:
			"--character":
				o.character = next
				i += 1
			"--characters":
				o.characters_folder = next
				i += 1
			"--check-character":
				o.check_character = next
				i += 1
			"--fresh":
				o.fresh = true
			"--verbose":
				o.verbose = true
			"--help", "-h":
				o.help = true
		i += 1
	return o
