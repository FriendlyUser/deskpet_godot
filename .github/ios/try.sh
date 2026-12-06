#!/usr/bin/env bash
# Tries the iOS build on a simulated iPhone. Run by .github/workflows/mobile.yml, on a Mac.
#
#   bash .github/ios/try.sh path/to/BuddyStudioDesktop.app out-dir
#
# The app is one built for the simulator. The script starts the newest iPhone the Mac has,
# installs the app, starts it and waits. Then it looks at two things: that the app is still
# running, and that a screenshot shows the room (.github/android/look.py tells a drawn room
# from a blank screen by the app's own colours). The screenshot, what the app printed and the
# result are kept in out-dir, and the script fails if either is not so.
#
# It is a start and a look, no more: nothing here taps the screen, and a simulator is not a
# phone. The Android build is tried far more thoroughly (.github/android/smoke.sh).
set -uo pipefail

app=$1
out=$2
mkdir -p "$out"
out="$(cd "$out" && pwd)"
here="$(cd "$(dirname "$0")" && pwd)"
failed=0
say() { echo "$*" | tee -a "$out/result.txt"; }

bundle="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Info.plist")"

# The first iPhone listed for the newest iOS this Mac has a simulator of.
phone="$(xcrun simctl list devices available --json | python3 -c '
import json, sys
best = None
for runtime, devices in json.load(sys.stdin)["devices"].items():
    if "iOS-" not in runtime:
        continue
    version = tuple(int(n) for n in runtime.split("iOS-")[-1].split("-") if n.isdigit())
    phones = [d for d in devices if d["name"].startswith("iPhone")]
    if phones and (best is None or version > best[0]):
        best = (version, phones[0])
if best:
    print("%s|%s, iOS %s" % (best[1]["udid"], best[1]["name"], ".".join(str(n) for n in best[0])))
')"
if [ -z "$phone" ]; then
  say "FAIL  this Mac has no simulated iPhone"
  exit 1
fi
udid="${phone%%|*}"
say "The phone: ${phone#*|}"
say "The app is built for: $(lipo -archs "$app/$(/usr/libexec/PlistBuddy -c 'Print :CFBundleExecutable' "$app/Info.plist")"). This Mac is $(uname -m)."
echo "---- for the log: the simulators' systems, and whether this Mac runs Intel programs ----"
xcrun simctl list runtimes
if arch -x86_64 /usr/bin/true 2> /dev/null; then echo "Intel programs run here (Rosetta)"; else echo "Intel programs do not run here"; fi

xcrun simctl boot "$udid" || true
# (Waits until the phone has started.)
xcrun simctl bootstatus "$udid" -b > "$out/boot.txt" 2>&1
if ! xcrun simctl install "$udid" "$app"; then
  say "FAIL  the app could not be installed"
  exit 1
fi
if ! xcrun simctl launch --stdout="$out/app-output.txt" --stderr="$out/app-errors.txt" "$udid" "$bundle"; then
  say "FAIL  the app could not be started"
  exit 1
fi

# Time to start and to draw the room. (A runner is slow, and this is the phone's first app.)
sleep 45
xcrun simctl io "$udid" screenshot "$out/room.png" > /dev/null 2>&1

# A running app has a number (its process) at the start of its line; one that stopped has "-".
line="$(xcrun simctl spawn "$udid" launchctl list | grep -F "UIKitApplication:$bundle" | head -1)"
if echo "$line" | grep -q '^[0-9]'; then
  say "ok    the app is still running after 45 seconds"
else
  say "FAIL  the app is not running after 45 seconds (the phone says: ${line:-nothing about it})"
  failed=1
fi

if seen="$(python3 "$here/../android/look.py" --need-room 10 "$out/room.png")"; then
  say "ok    the screenshot shows the room ($seen)"
else
  say "FAIL  the screenshot does not show the room ($seen)"
  failed=1
fi

echo "---- what the app printed (the last lines) ----"
tail -40 "$out/app-output.txt" 2> /dev/null
tail -20 "$out/app-errors.txt" 2> /dev/null
xcrun simctl shutdown "$udid" > /dev/null 2>&1 || true
exit $failed
