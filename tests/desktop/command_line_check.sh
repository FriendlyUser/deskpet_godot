#!/usr/bin/env bash
# Runs every command-line option of the app and checks its exit code, what it prints and the
# files it makes: checking buddies, exporting (GIF, sheet, frames, scaled, over a colour), adding
# buddies (a GIF, a picture, a character pack, an update, a new one from the template, the inbox),
# AI prompts, labels, the options that must be refused, playing a sound (as the app does, in a
# copy of itself), starting the app ten ways (two of them with a game of hide and seek on, two
# fishing, two with a timer counting down, one with every mate in a hat and a colour), three more
# times quitting a few frames in, and Buddy Studio and two of its tools on their own.
# Each one must also leave nothing behind when Godot shuts down (no "leaked at exit" or "still in
# use at exit" line) and hit no script error, nor a shader that does not compile ("SHADER ERROR").
#
#   tests/desktop/command_line_check.sh                # godot from the PATH
#   GODOT=/path/to/godot tests/desktop/command_line_check.sh
#
# Linux only: the starts need a display (it uses xvfb-run when there is none), and the
# exported files are checked with Python's Pillow (pip install pillow). Exits with 1 if anything
# fails. Nothing outside a temporary folder is touched: HOME, and the XDG folders Godot keeps user
# data in when they are set, point into it for the run.
set -u
cd "$(dirname "$0")/../.."
if ! python3 -c "import PIL" 2> /dev/null; then
	echo "This check needs Python's Pillow, to make pictures and check the exported ones:"
	echo "  sudo apt-get install python3-pil    (or: python3 -m pip install pillow)"
	exit 1
fi
GODOT=${GODOT:-godot}
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
export HOME="$WORK/home"
export XDG_DATA_HOME="$HOME/.local/share" XDG_CONFIG_HOME="$HOME/.config" XDG_CACHE_HOME="$HOME/.cache"
mkdir -p "$HOME"
OUT="$WORK/out"
mkdir -p "$OUT"
DISPLAY_RUN=()
[ -z "${DISPLAY:-}" ] && DISPLAY_RUN=(xvfb-run -a -s "-screen 0 1920x1080x24")
pass=0
fail=0

ok() { echo "  ok    $1"; pass=$((pass + 1)); }
bad() { echo "  FAIL  $1"; fail=$((fail + 1)); }

# run <expected exit code> <what> <pattern the output must hold, or -> -- <options...>
run() {
	local want=$1 what=$2 pattern=$3
	shift 4
	local log="$OUT/last.log"
	timeout 180 "$GODOT" --headless --path . -- "$@" > "$log" 2>&1
	local got=$?
	local left="SCRIPT ERROR|SHADER ERROR|leaked at exit|still in use at exit"
	if [ "$got" = "$want" ] && { [ "$pattern" = "-" ] || grep -qE -- "$pattern" "$log"; } && ! grep -qE "$left" "$log"; then
		ok "$what"
	elif grep -qE "$left" "$log"; then
		bad "$what (exit $got, wanted $want; it hit a script or shader error or left something behind at exit)"
		grep -E "$left" "$log" | head -3 | sed 's/^/        /'
	else
		bad "$what (exit $got, wanted $want)"
		tail -5 "$log" | sed 's/^/        /'
	fi
}

echo "Command line"
"$GODOT" --headless --import > /dev/null 2>&1
run 0 "--help lists every option" "--export <id or folder>" -- --help
run 0 "--list-characters lists the buddies" "pebble" -- --list-characters
for c in panda hana kori ember lightbulb sherlock dracula pebble scarecrow jester frankie biscuit mochi twiga kibo lark rowan; do
	run 0 "--check-character $c: everything looks good" "Everything looks good" -- --check-character "res://characters/$c"
done
# (By name rather than by folder, the buddy is looked for among the Workshop ones too, which asks
# Steam: a switched-off one, which must not be left behind when the job quits.)
run 0 "--check-character kori, by name" "Everything looks good" -- --check-character kori
run 0 "--check-character says where the hat sits in each animation" "hat at \(" -- --check-character kori
run 0 "--help lists --hat and --colour" "--colour <id>" -- --help
run 2 "--hat with a hat there is not is refused (exit 2)" "-" -- --hat fedora
run 2 "--colour with a colour there is not is refused (exit 2)" "-" -- --colour plaid
run 1 "--check-character on a missing folder is a problem (exit 1)" "PROBLEM" -- --check-character /no/such/folder

run 0 "--export a GIF" "-" -- --export pebble --clip dance --format gif --out "$OUT/gif"
run 0 "--export a half-size sprite sheet" "-" -- --export kori --clip idle --format sheet --scale 0.5 --out "$OUT/sheet"
run 0 "--export PNG frames" "-" -- --export sherlock --clip walk --format frames --out "$OUT/frames"
run 0 "--export over a white background" "-" -- --export dracula --clip sit --background "#ffffff" --out "$OUT/white"
run 0 "--export every animation of a buddy" "-" -- --export ember --out "$OUT/all"
run 2 "--export with an unknown format is refused (exit 2)" "-" -- --export kori --format nonsense
if python3 - "$OUT" <<'PY'
import glob, sys
from PIL import Image
out = sys.argv[1]
failed = False
def check(cond, what):
    global failed
    print(("  ok    " if cond else "  FAIL  ") + what)
    failed = failed or not cond
gif = glob.glob(out + "/gif/**/*.gif", recursive=True)
check(bool(gif) and Image.open(gif[0]).n_frames == 20, "the GIF has all 20 frames of Flipper Flap")
sheet = glob.glob(out + "/sheet/**/*.png", recursive=True)
check(len(sheet) == 1 and Image.open(sheet[0]).size[1] > 0, "the sprite sheet was written")
check(len(glob.glob(out + "/frames/**/*.png", recursive=True)) == 18, "every PNG frame of the walk was written")
white = glob.glob(out + "/white/**/*.gif", recursive=True)
check(bool(white) and Image.open(white[0]).convert("RGBA").getpixel((0, 0)) == (255, 255, 255, 255), "over white, the corner is white and solid")
check(len(glob.glob(out + "/all/**/*.*", recursive=True)) >= 10, "all of Ember's animations were exported")
# Pictures to add as buddies, for the steps after this.
frames = [Image.new("RGBA", (40, 56), (0, 0, 0, 0)) for _ in range(4)]
for i, f in enumerate(frames):
    for x in range(8 + i, 30 + i):
        for y in range(8, 50):
            f.putpixel((x, y), (200, 80 + i * 30, 60, 255))
frames[0].save(out + "/CLI Gif.gif", save_all=True, append_images=frames[1:], duration=100, loop=0, disposal=2, transparency=0)
frames[0].save(out + "/cli picture.png")
sys.exit(1 if failed else 0)
PY
then pass=$((pass + 5)); else fail=$((fail + 1)); fi

mkdir -p "$OUT/to"
run 0 "--add-character a GIF" "Added" -- --add-character "$OUT/CLI Gif.gif" --to "$OUT/to"
run 0 "--add-character a picture, with a name" "Added" -- --add-character "$OUT/cli picture.png" --name "Named Buddy" --to "$OUT/to"
(cd characters && zip -qr "$OUT/pack-pebble.zip" pebble -x "pebble/_source/*" "*.import")
run 0 "--add-character a character pack (.zip)" "Added" -- --add-character "$OUT/pack-pebble.zip" --to "$OUT/to"
run 0 "--add-character the same GIF again with --update" "Updated|Added" -- --add-character "$OUT/CLI Gif.gif" --update --to "$OUT/to"
run 0 "--new-character makes one from the template" "-" -- --new-character "Template Buddy" --to "$OUT/to"
# (The pack becomes pebble-2: a buddy that ships with the app is never replaced by one of the same name.)
for made in cli-gif named-buddy pebble-2 template-buddy; do
	if [ -d "$OUT/to/$made" ]; then ok "made the $made folder"; else bad "did not make the $made folder"; fi
done
inbox="$HOME/.local/share/Buddy Studio Desktop/inbox"
mkdir -p "$inbox"
cp "$OUT/cli picture.png" "$inbox/Inbox Pic.png"  # just arrived: --import-inbox must wait for it
run 0 "--import-inbox adds what has just arrived in the inbox" "Added Inbox Pic" -- --import-inbox
[ -f "$inbox/_done/Inbox Pic.png" ] && ok "and moves it into _done" || bad "the inbox file was not moved into _done"

run 0 "--ai-prompt prints prompts for a buddy" "[Ss]prite sheet" -- --ai-prompt kori --clip walk
run 0 "--list-labels prints the labels as JSON" '"menu.quit"' -- --list-labels
run 0 "--write-labels writes them to a file" "-" -- --write-labels "$OUT/labels.json"
python3 -c "import json, sys; json.load(open(sys.argv[1]))" "$OUT/labels.json" && ok "the labels file is JSON" || bad "the labels file is not JSON"
run 2 "--config with a missing file is refused (exit 2)" "-" -- --config /no/such.json
run 2 "--character without a value is refused (exit 2)" "-" -- --character
run 2 "--timer without a number of minutes is refused (exit 2)" "--timer takes|needs a value" -- --timer
run 2 "--timer 0 is refused (exit 2)" "--timer takes a number of minutes from 1 to 600" -- --timer 0
run 0 "--help lists --timer" "--timer <minutes>" -- --help

# A sound, the way the app plays one: by a second copy of itself with no window, which plays the
# file and quits. First with no sound output at all (the "Dummy" driver the app itself runs with),
# then as the app starts that copy, with the system's real driver: on a computer with no sound, as
# the one the checks run on may be, Godot falls back to no output and the copy still ends well.
run 0 "--help lists --play-sound" "--play-sound <file>" -- --help
run 0 "--play-sound plays a sound that comes with the app, and quits" "-" -- --play-sound res://sounds/chime.wav --volume 0.5
# (One of the user's own, as from a folder they chose for their sounds: any folder, a space in its name.)
mkdir -p "$OUT/my sounds"
cp sounds/chime.wav "$OUT/my sounds/Tour bell.wav"
run 0 "--play-sound plays a sound of the user's own from a folder of theirs, and quits" "-" -- --play-sound "$OUT/my sounds/Tour bell.wav" --volume 0.5
run 1 "--play-sound with a file that is not there is a problem (exit 1)" "is not a sound that can be played" -- --play-sound /no/such/sound.wav
run 1 "--play-sound with a file that is not a sound is a problem (exit 1)" "is not a sound that can be played" -- --play-sound "$OUT/cli picture.png"
run 2 "--play-sound without a file is refused (exit 2)" "needs a sound file" -- --play-sound
for sound in chime alarm eating sleeping; do
	started=$(date +%s)
	timeout 60 "$GODOT" --headless --audio-driver PulseAudio --path . -- --play-sound "res://sounds/$sound.wav" --volume 0.3 > "$OUT/sound.log" 2>&1
	code=$?
	took=$(($(date +%s) - started))
	if [ "$code" = 0 ] && [ "$took" -le 20 ] && ! grep -qE "SCRIPT ERROR|SHADER ERROR|leaked at exit|still in use at exit" "$OUT/sound.log"; then
		ok "the copy that plays the $sound sound, with the system's audio driver, plays it and quits ($took s)"
	else
		bad "the copy that plays the $sound sound, with the system's audio driver (exit $code after $took s)"
		tail -5 "$OUT/sound.log" | sed 's/^/        /'
	fi
done

for args in "--fresh" "--fresh --inside --character pebble" "--fresh --studio" "--fresh --hide-and-seek" \
		"--fresh --inside --character pebble --hide-and-seek" "--fresh --fish-soon --verbose" \
		"--fresh --inside --character pebble --fish-soon --verbose" "--fresh --timer 25 --verbose" \
		"--fresh --inside --character pebble --timer 1 --verbose" "--fresh --character kori --hat crown --colour mint"; do
	# Fishing runs go on long enough for a catch to land and lie about (and say so, with --verbose),
	# so that what quits with it is a catch's window and its physics too.
	frames=180
	case "$args" in *--fish-soon*) frames=900 ;; esac
	# shellcheck disable=SC2086
	timeout 180 "${DISPLAY_RUN[@]}" "$GODOT" --rendering-driver opengl3 --quit-after $frames --path . -- $args > "$OUT/start.log" 2>&1
	code=$?
	if [ "$code" = 0 ] && ! grep -qE "SCRIPT ERROR|SHADER ERROR|leaked at exit|still in use at exit" "$OUT/start.log"; then
		ok "starts and quits cleanly: $args"
	else
		bad "starts and quits cleanly: $args (exit $code)"
		grep -E "SCRIPT ERROR|SHADER ERROR|leaked|still in use" "$OUT/start.log" | head -3 | sed 's/^/        /'
	fi
	case "$args" in
		*--fish-soon*)
			if grep -q "Fishing: caught" "$OUT/start.log"; then ok "and lands a catch first: $args"
			else bad "lands no catch before it quits: $args"; fi ;;
		*--timer*)
			if grep -q "Timer: " "$OUT/start.log"; then ok "and quits with a timer counting down: $args"
			else bad "starts no timer: $args"; fi ;;
	esac
done
# Buddy Studio and two of its tools on their own, as the README says they run (docs/EXTENDING.md
# starts Buddy Studio this way): none of them has the app's Steam, so what they ask of Steam must
# not be left behind either.
for scene in res://tools/buddy_studio.tscn res://tools/character_preview.tscn res://tools/animation_editor.tscn; do
	timeout 180 "${DISPLAY_RUN[@]}" "$GODOT" --rendering-driver opengl3 --quit-after 180 --path . "$scene" > "$OUT/start.log" 2>&1
	code=$?
	if [ "$code" = 0 ] && ! grep -qE "SCRIPT ERROR|SHADER ERROR|leaked at exit|still in use at exit" "$OUT/start.log"; then
		ok "opens on its own and quits cleanly: $scene"
	else
		bad "opens on its own and quits cleanly: $scene (exit $code)"
		grep -E "SCRIPT ERROR|SHADER ERROR|leaked|still in use" "$OUT/start.log" | head -3 | sed 's/^/        /'
	fi
done
# Godot's own way out a few frames in (--quit-after skips the app's quit), while the first clips are
# still being decoded: background work still waiting for a thread once hung Godot as it shut down.
for frames in 10 20 40; do
	timeout 120 "${DISPLAY_RUN[@]}" "$GODOT" --rendering-driver opengl3 --quit-after $frames --path . -- --fresh --character pebble > "$OUT/start.log" 2>&1
	code=$?
	if [ "$code" = 0 ] && ! grep -qE "SCRIPT ERROR|SHADER ERROR|leaked at exit|still in use at exit" "$OUT/start.log"; then
		ok "quits cleanly $frames frames in, with clips still being decoded"
	else
		bad "quits cleanly $frames frames in, with clips still being decoded (exit $code)"
		grep -E "SCRIPT ERROR|SHADER ERROR|leaked|still in use" "$OUT/start.log" | head -3 | sed 's/^/        /'
	fi
done

echo
echo "$pass passed, $fail failed"
[ "$fail" = 0 ]
