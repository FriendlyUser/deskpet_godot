#!/usr/bin/env bash
# Starts the app several times, switches every mate to another buddy again and again, and quits
# right after a switch, while animations are still being decoded (tests/desktop/quit_check.gd).
# Each time, the app must close by itself within EXIT_SECONDS of saying "QUIT NOW", with none
# of its background work left as Godot shuts down. Exits with 1 if it ever does not (a stuck
# process is killed).
#
#   tests/desktop/quit_check.sh                  # 5 rounds, godot from the PATH
#   ROUNDS=10 LOAD=1 GODOT=/path/to/godot tests/desktop/quit_check.sh
#
# LOAD=1 keeps every CPU core busy meanwhile (with throwaway Python loops), which makes a race
# at shutdown far more likely to show. Linux only; uses xvfb-run when there is no display.
set -u
cd "$(dirname "$0")/../.."
GODOT=${GODOT:-godot}
ROUNDS=${ROUNDS:-5}
EXIT_SECONDS=${EXIT_SECONDS:-20}
WORK=$(mktemp -d)
HOGS=()
cleanup() {
	for h in "${HOGS[@]}"; do kill "$h" 2> /dev/null; done
	rm -rf "$WORK"
}
trap cleanup EXIT
if [ "${LOAD:-0}" = 1 ]; then
	for _ in $(seq "$(nproc)"); do
		python3 -c "while True: pass" &
		HOGS+=($!)
	done
fi
DISPLAY_RUN=()
[ -z "${DISPLAY:-}" ] && DISPLAY_RUN=(xvfb-run -a -s "-screen 0 1920x1080x24")
"$GODOT" --headless --import > /dev/null 2>&1
failed=0
for round in $(seq "$ROUNDS"); do
	log="$WORK/round$round.log"
	# (A home of its own for each round, and the XDG folders Godot keeps user data in when they are
	# set, in it too, so nothing outside WORK is touched.)
	home="$WORK/home$round"
	HOME="$home" XDG_DATA_HOME="$home/.local/share" XDG_CONFIG_HOME="$home/.config" XDG_CACHE_HOME="$home/.cache" \
		"${DISPLAY_RUN[@]}" "$GODOT" --rendering-driver opengl3 --path . \
		-s tests/desktop/quit_check.gd -- --fresh > "$log" 2>&1 &
	runner=$!
	# Wait for the quit (at most two minutes), then for the process to end.
	for _ in $(seq 240); do
		grep -q "^QUIT NOW" "$log" && break
		kill -0 "$runner" 2> /dev/null || break
		sleep 0.5
	done
	quit_at=$SECONDS
	for _ in $(seq $((EXIT_SECONDS * 2))); do
		kill -0 "$runner" 2> /dev/null || break
		sleep 0.5
	done
	if kill -0 "$runner" 2> /dev/null; then
		echo "  FAIL  round $round: still running ${EXIT_SECONDS} s after quitting ($(grep -o 'QUIT NOW.*' "$log"))"
		pkill -KILL -P "$runner" 2> /dev/null
		pkill -KILL -f "quit_check.gd" 2> /dev/null
		kill -KILL "$runner" 2> /dev/null
		failed=$((failed + 1))
	elif ! grep -q "^QUIT NOW" "$log"; then
		echo "  FAIL  round $round: ended before quitting"
		tail -5 "$log" | sed 's/^/        /'
		failed=$((failed + 1))
	elif ! grep -q "^BACKGROUND WORK LEFT AT EXIT: 0$" "$log"; then
		echo "  FAIL  round $round: closed, but background work was left as Godot shut down ($(grep -o 'BACKGROUND WORK LEFT.*' "$log" || echo 'not reported'))"
		failed=$((failed + 1))
	elif grep -qE "SCRIPT ERROR|leaked at exit|still in use at exit" "$log"; then
		echo "  FAIL  round $round: closed, but with errors"
		grep -E "SCRIPT ERROR|leaked at exit|still in use at exit" "$log" | head -3 | sed 's/^/        /'
		failed=$((failed + 1))
	else
		echo "  ok    round $round: closed $((SECONDS - quit_at)) s after quitting ($(grep -o 'QUIT NOW.*' "$log" | cut -c10-))"
	fi
	wait "$runner" 2> /dev/null
done
echo
echo "$((ROUNDS - failed)) of $ROUNDS rounds closed by themselves"
[ "$failed" = 0 ]
