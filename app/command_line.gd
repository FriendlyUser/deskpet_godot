class_name CommandLine
## Command-line options. Running with none just starts the mates.
##
## When running from the Godot editor or the [code]godot[/code] command, put the options
## after a lone [code]--[/code] so Godot does not try to read them itself:
## [codeblock]
## godot --path . -- --character remix --fresh
## [/codeblock]
## An exported game reads them directly: [code]BuddyStudioDesktop.exe --character remix[/code].
##
## The options in the "automation" part of [constant HELP_TEXT] do one job and quit, without
## showing a mate, so scripts, installers and build pipelines can add buddies and make exports.
## They are carried out by [BatchCommands].

const HELP_TEXT := """Buddy Studio Desktop - a dancing desktop mate

Usage: BuddyStudioDesktop [options]

Running the mates
  --character <id>            Start with this character (a folder name, such as kori or remix)
  --hat <id>                  Put this hat on every mate for this run: party, crown, top_hat,
                              cowboy, witch, bobble, chef, santa, flowers, bow, or none
  --colour <id>               Show every mate in these colours for this run: rose, gold, mint,
                              sky, lilac, midnight, snow, or own (its own colours)
  --characters <folder>       Also look for character folders here (searched first)
  --config <file>             Also read toolkit settings from this JSON file (see config/)
  --studio                    Open Buddy Studio (settings, and making and editing buddies)
                              instead of the mates
  --inside                    Keep the mates inside the app's own window, as on a phone
  --fresh                     Ignore saved settings for this run, and do not save any
  --dance                     Start with the dance party on (every mate dances until it is
                              switched off in the menu)
  --nap                       Start with every mate asleep (until it is clicked)
  --hide-and-seek             Start a game of hide and seek: the first two mates play
                              together, or a mate on its own hides from you
  --race                      Open the mates' race and start one with every mate
  --fish                      Send the first mate fishing (its first bite takes a minute)
      --fish-soon             ...with bites coming ten times as soon (for a quick look)
  --timer <minutes>           Start a timer on the first mate (1 to 600 minutes): it counts
                              down above its head and rings when the time is up
  --verbose                   Print details while running
  --help                      Show this text and quit

Automation (each does its job, prints a report and quits; exit code 0 = success)
  --add-character <path>      Add a buddy from a folder, .zip, picture or GIF. Repeat it to
                              add several; loose pictures given together make one buddy.
      --name <text>           ...and call it this (its menu name; the folder is made from it)
      --update                ...updating a buddy of the same name instead of adding a copy
      --replace               ...replacing a buddy of the same name
      --to <folder>           ...into this characters folder instead of the usual one
  --new-character <name>      Make a new buddy from the example pictures (use --to as above)
  --import-inbox              Add everything waiting in the inbox folder
  --check-character <folder>  Check a character folder and print a report
  --list-characters           List every buddy that can be picked, and where it lives
  --export <id or folder>     Save a buddy's animations as files:
      --clip <name|all>       ...this animation, or all of them (default: all)
      --format <gif|sheet|frames>   ...as an animated GIF (default), a PNG sprite sheet,
                              or one PNG per frame
      --out <folder>          ...into this folder (default: the exports folder)
      --scale <number>        ...resized (0.5 = half size)
      --background <colour>   ...over a colour such as "#ffffff" instead of transparent
  --ai-prompt <id or name>    Print AI prompts for a buddy's pictures (copy them into any AI
      --clip <name|all>       image tool; nothing is sent anywhere). Default: every picture.
  --list-labels               Print every renamable label and its current text, as JSON
  --write-labels <file>       Write every label to a JSON file, ready to edit
  --play-sound <file>         Play a sound file (WAV, OGG or MP3) and quit. This is how the
      --volume <number>       app plays its own sounds, each in a copy of itself started with
                              "--headless --audio-driver <driver>" in front: without those
                              two, nothing is heard. The volume is from 0 to 1 (default: 1)
"""

## The options in [constant HELP_TEXT] that belong to a feature ([Features]), each with the
## features of which the build must have one for it to be listed.
const FEATURE_OPTIONS := {
	"--hide-and-seek": ["hide_and_seek", "hide_and_seek_mates"],
	"--race": ["racing"],
	"--fish": ["fishing"],
	"--fish-soon": ["fishing"],
	"--timer": ["timers"],
	"--hat": ["hats"],
	"--colour": ["colours"],
	"--import-inbox": ["inbox"],
	"--play-sound": ["sounds"],
	"--volume": ["sounds"],
}


## The character to start with, or "" for the saved one.
var character := ""
## The hat every mate wears for this run (--hat): one of [constant HatArt.HATS], "none", or "" for
## each mate's own.
var hat := ""
## The colours every mate is shown in for this run (--colour): one of
## [constant ColourVariants.VARIANTS], "own", or "" for each mate's own.
var colour := ""
## An extra folder to look for characters in, or "".
var characters_folder := ""
## An extra settings file, or "".
var config_file := ""
## A character folder to check (and then quit), or "".
var check_character := ""
var fresh := false
var verbose := false
var help := false
## Open Buddy Studio on its own, instead of the desktop mates (--studio).
var studio := false
## Keep the mates inside the app's own window, as on a phone (--inside). See [Platform].
var inside := false
## Start with the dance party on (--dance).
var dance := false
## Start with every mate asleep, until it is clicked (--nap).
var nap := false
## Start a game of hide and seek (--hide-and-seek): see [HideAndSeek].
var hide_and_seek := false
## Open the mates' race and start one (--race): see [RaceView].
var race := false
## Send the first mate fishing (--fish): see [Fishing]. Its first bite takes the longest wait, a
## minute ([member Fishing.first_wait]). With --fish-soon, bites come ten times as soon (the first
## too, at a time picked at random), and neither the trip nor what is caught counts towards an
## achievement.
var fish := false
var fish_soon := false
## Start a timer of this many minutes on the first mate (--timer), or 0 for none: see [Timers].
var timer := 0

## Paths to add as buddies (--add-character, repeatable).
var add_characters := PackedStringArray()
## The name for an added or new buddy (--name).
var name := ""
## "new", "update" or "replace" (--update, --replace).
var mode := "new"
## The characters folder to add to (--to), or "" for the usual one.
var destination := ""
## The name of a buddy to make from the template (--new-character), or "".
var new_character := ""
## Add what is in the inbox, then quit (--import-inbox).
var import_inbox := false
## List the buddies, then quit (--list-characters).
var list_characters := false
## A buddy to export (--export), or "".
var export_character := ""
## The animation to export or write a prompt for (--clip): a name, or "all".
var clip := "all"
## "gif", "sheet" or "frames" (--format).
var export_format := "gif"
## Where exports go (--out), or "" for the exports folder.
var out_folder := ""
## Size multiplier for exports (--scale).
var scale := 1.0
## A colour to export over (--background), or "" for transparent.
var background := ""
## A buddy (or a new buddy's name) to write AI prompts for (--ai-prompt), or "".
var ai_prompt := ""
## Print the labels, then quit (--list-labels).
var list_labels := false
## A file to write every label to (--write-labels), or "".
var write_labels := ""
## A sound file to play, and then quit (--play-sound): see [SoundHelper]. "" for none.
var play_sound := ""
## How loud to play it, from 0 to 1 (--volume).
var volume := 1.0
## What is wrong with the options ("" if nothing): one that needs a value was given none, or
## was given one it cannot use. The app says so and quits rather than guessing.
var problem := ""

## The values --format takes.
const FORMATS := ["gif", "sheet", "frames"]


## [constant HELP_TEXT] as [param build] has it (the build in use, if left out): without the
## options of the features it leaves out, which would do nothing, nor the lines describing them.
static func help_text(build: BuddyConfig = null) -> String:
	var lines := PackedStringArray()
	var leaving_out := false
	for line in HELP_TEXT.split("\n"):
		var stripped := line.strip_edges()
		if stripped.begins_with("-"):
			var option := stripped.get_slice(" ", 0)
			leaving_out = FEATURE_OPTIONS.has(option) and not (FEATURE_OPTIONS[option] as Array).any(
				func(id: String) -> bool: return Features.in_build(id, build))
		elif not line.begins_with("    "):
			leaving_out = false  # (a heading, or a blank line)
		if not leaving_out:
			lines.append(line)
	return "\n".join(lines)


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
		if next.begins_with("--"):
			next = ""  # the next option, not a value for this one
		# Options that take a value use up the next word too.
		var takes_value := true
		match word:
			"--character":
				o.character = next
			"--hat":
				o.hat = next.to_lower()
				if next != "" and o.hat != "none" and not HatArt.HATS.has(o.hat):
					o.problem = "--hat takes one of: %s or none (not \"%s\")" % [", ".join(HatArt.HATS), next]
			"--colour", "--color":
				o.colour = next.to_lower()
				if next != "" and o.colour != "own" and not ColourVariants.VARIANTS.has(o.colour):
					o.problem = "--colour takes one of: %s or own (not \"%s\")" % [", ".join(ColourVariants.VARIANTS), next]
			"--characters":
				o.characters_folder = next
			"--config":
				o.config_file = next
			"--check-character":
				o.check_character = next
			"--add-character":
				if next != "":
					o.add_characters.append(next)
			"--name":
				o.name = next
			"--to":
				o.destination = next
			"--new-character":
				o.new_character = next
			"--export":
				o.export_character = next
			"--clip":
				o.clip = next if next != "" else "all"
			"--format":
				o.export_format = next.to_lower()
				if next != "" and not FORMATS.has(o.export_format):
					o.problem = "--format takes one of: %s (not \"%s\")" % [", ".join(FORMATS), next]
			"--out":
				o.out_folder = next
			"--scale":
				o.scale = clampf(next.to_float(), 0.05, 8.0) if next.is_valid_float() else 1.0
			"--background":
				o.background = next
			"--ai-prompt":
				o.ai_prompt = next
			"--write-labels":
				o.write_labels = next
			"--play-sound":
				o.play_sound = next
			"--volume":
				o.volume = clampf(next.to_float(), 0.0, 1.0) if next.is_valid_float() else 1.0
			"--timer":
				o.timer = next.to_int() if next.is_valid_int() else 0
				if next != "" and (o.timer < 1 or o.timer > Timers.MOST_MINUTES):
					o.timer = 0
					o.problem = "--timer takes a number of minutes from 1 to %d (not \"%s\")" % [Timers.MOST_MINUTES, next]
			_:
				takes_value = false
				match word:
					"--fresh":
						o.fresh = true
					"--verbose":
						o.verbose = true
					"--studio":
						o.studio = true
					"--inside":
						o.inside = true
					"--dance":
						o.dance = true
					"--nap":
						o.nap = true
					"--hide-and-seek":
						o.hide_and_seek = true
					"--race":
						o.race = true
					"--fish":
						o.fish = true
					"--fish-soon":
						o.fish = true
						o.fish_soon = true
					"--help", "-h":
						o.help = true
					"--update":
						o.mode = "update"
					"--replace":
						o.mode = "replace"
					"--import-inbox":
						o.import_inbox = true
					"--list-characters":
						o.list_characters = true
					"--list-labels":
						o.list_labels = true
		if takes_value and next == "" and o.problem == "":
			o.problem = "%s needs a value after it" % word
		i += 2 if takes_value and next != "" else 1
	return o


## True when the options ask for a job to be done instead of starting the mates.
func is_batch() -> bool:
	return check_character != "" or not add_characters.is_empty() or new_character != "" \
			or import_inbox or list_characters or export_character != "" or ai_prompt != "" \
			or list_labels or write_labels != ""
