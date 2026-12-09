#!/usr/bin/env bash
# Tries the Android build on an emulated phone. Run by .github/workflows/build.yml.
#
#   bash .github/android/smoke.sh BuddyStudioDesktop.apk out-dir
#
# The APK is one exported with --verbose built in (see the workflow), so the app says in the
# phone's log what it is doing and where its buttons are. The script installs and starts it,
# then, as a person would with a finger: opens Settings,
# flips a switch, swipes the page from a switch (which must scroll it and flip nothing), adds a
# character from a GIF with the phone's own file picker, and closes
# Settings again with the Back button. Then it gives the app a reminder, sends the app to the
# background, waits for Android to put up the reminder's notification, and taps it. Screenshots
# and the log are kept in out-dir, and the script fails if any step did not happen.
set -uo pipefail

apk=$1
out=$2
pkg=com.friendlyuser.pocketbuddies
mkdir -p "$out"
failed=0

# Takes a screenshot, and says in the log what is in it (see look.py).
shot() {
  adb exec-out screencap -p > "$out/$1.png"
  python3 "$(dirname "$0")/look.py" "$out/$1.png" || true
}
log() { echo "== $*"; }
# The app's own lines in the phone's log (Godot prints under the tag "godot"). They are
# collected in a file as they come, so none is lost when the phone's log fills up and starts over.
app_log() { cat "$out/app-log.txt" 2> /dev/null; }
# check "what is being checked" "a line the app must have logged"
check() {
  if app_log | grep -q -F -- "$2"; then
    echo "ok    $1"
  else
    echo "FAIL  $1   (the app did not log: $2)"
    failed=1
  fi
}
# Waits up to $2 seconds for the app to log a line containing $1.
wait_for() {
  for _ in $(seq 1 "$2"); do
    app_log | grep -q -F -- "$1" && return 0
    sleep 1
  done
  return 1
}
# Where the app last said the button called $1 is ("x y"), or nothing. (A button the page has
# been scrolled past is above the top of the screen, at a y below 0.)
button() {
  app_log | grep -F -- "button \"$1\" at " | tail -1 | sed -E 's/.* at (-?[0-9]+),(-?[0-9]+).*/\1 \2/'
}
# The Settings page as the app last described it, in pixels on the screen: the part of it in
# sight (its top and its bottom), how long the whole page is, and the middle of its scroll bar's
# handle: "top bottom length x y". The last two are left out when the page has no scroll bar
# (it all fits), and there is nothing at all if the app has not said.
page() {
  app_log | grep -F -- "Settings page shows " | tail -1 |
    sed -n -E 's/.* shows (-?[0-9]+) to (-?[0-9]+) of ([0-9]+)(; the handle of its scroll bar at (-?[0-9]+),(-?[0-9]+))?.*/\1 \2 \3 \5 \6/p'
}
# How many times the app has said where everything on the Settings page is. It says it when the
# page opens, and again each time the page has been scrolled, once it has come to rest.
listings() {
  app_log | grep -c -F -- "Settings page shows "
}
# Brings the button called $1 on the Settings page well inside the part of the page that is in
# sight, so that all of it is on the screen. A finger on the page itself does not move it: the
# page is nearly all cards, and a Godot panel keeps a touch to itself instead of passing it on
# to the page behind it (only the narrow gaps between the cards would do). So the page is moved
# the way a person can move it, by dragging the handle of its scroll bar, as far as should bring
# the button to the middle of what is in sight. Then the app says where everything is now, and
# that is looked at again: eight drags at most, however long the page has grown. Fails, rather
# than leaving the button where it cannot be pressed.
into_view() {
  local name=$1 room=130 round y top bottom length hx hy move to listed
  for round in $(seq 1 8); do
    y=$(button "$name")
    y=${y#* }
    read -r top bottom length hx hy <<< "$(page)"
    if [ -z "$top" ]; then
      echo "FAIL  the app never said which part of the Settings page is in sight"
      failed=1
      return 1
    fi
    if [ "$y" -ge $((top + room)) ] && [ "$y" -le $((bottom - room)) ]; then
      if [ "$round" -gt 1 ]; then
        echo "ok    \"$name\" is in sight on the Settings page, at $(button "$name") (the page shows $top to $bottom of $length)"
      fi
      return 0
    fi
    if [ -z "$hy" ]; then
      echo "FAIL  \"$name\" is at y $y, out of sight, and the page (showing $top to $bottom) has no scroll bar"
      failed=1
      return 1
    fi
    # (The handle is to the scroll bar what the part in sight is to the whole page.)
    move=$(((y - (top + bottom) / 2) * (bottom - top) / length))
    to=$((hy + move))
    if [ "$to" -lt "$top" ]; then to=$top; fi
    if [ "$to" -gt "$bottom" ]; then to=$bottom; fi
    echo "\"$name\" is at y $y, and the page shows $top to $bottom of $length: dragging the handle of its scroll bar from $hx,$hy to $hx,$to"
    listed=$(listings)
    adb shell input swipe "$hx" "$hy" "$hx" "$to" 1000
    # The app says where everything is a moment after the page has moved; wait for that, and
    # then until it has said nothing new for a couple of seconds (the page has come to rest).
    for _ in $(seq 1 15); do
      [ "$(listings)" -gt "$listed" ] && break
      sleep 1
    done
    if [ "$(listings)" -gt "$listed" ]; then
      listed=$(listings)
      sleep 2
      while [ "$(listings)" -gt "$listed" ]; do
        listed=$(listings)
        sleep 2
      done
    else
      echo "(the page did not move: try $round of 8)"
      patience "scroll-$round"
    fi
  done
  echo "FAIL  \"$name\" could not be brought into sight on the Settings page (it is at y $y, and the page shows $top to $bottom)"
  failed=1
  return 1
}
# Presses the button called $1 where the app says it is. A button on the Settings page is
# brought into sight first (see into_view), and is not pressed if it cannot be. (The page's
# heading, with Help and Close, is above the part that scrolls, and stays where it is.)
press() {
  local xy top
  xy=$(button "$1")
  if [ -z "$xy" ]; then
    echo "FAIL  the app never said where \"$1\" is"
    failed=1
    return 1
  fi
  if app_log | grep -q -F -- "Settings button \"$1\" at "; then
    read -r top _ <<< "$(page)"
    if [ -z "$top" ] || [ "${xy#* }" -ge "$top" ] || [ "${xy#* }" -lt 0 ]; then
      into_view "$1" || return 1
      xy=$(button "$1")
    fi
  fi
  echo "pressing \"$1\" at $xy"
  # shellcheck disable=SC2086
  adb shell input tap $xy
}
# Taps the first thing on the screen whose text is $1, as Android's own screens (the file
# picker) describe themselves; what was on the screen is kept as ui-$2.xml.
tap_text() {
  local want=$1 tag=$2 xy
  adb shell uiautomator dump /sdcard/ui.xml > /dev/null 2>&1
  adb pull /sdcard/ui.xml "$out/ui-$tag.xml" > /dev/null 2>&1
  xy=$(python3 - "$out/ui-$tag.xml" "$want" <<'PY'
import re, sys, xml.etree.ElementTree as ET
want = sys.argv[2].lower()
try:
    nodes = list(ET.parse(sys.argv[1]).iter("node"))
except Exception:
    nodes = []
for node in nodes:
    if want in (node.get("text", "").strip().lower(), node.get("content-desc", "").strip().lower()):
        x0, y0, x1, y1 = map(int, re.findall(r"-?\d+", node.get("bounds", "")))
        print((x0 + x1) // 2, (y0 + y1) // 2)
        break
PY
)
  if [ -z "$xy" ]; then
    echo "nothing on the screen says '$want'"
    return 1
  fi
  echo "tapping '$want' at $xy"
  # shellcheck disable=SC2086
  adb shell input tap $xy
}
# Everything Android's own screen says, on one line (to see where a picker step went wrong).
screen_says() {
  python3 - "$1" <<'PY'
import sys, xml.etree.ElementTree as ET
try:
    words = [n.get("text") or n.get("content-desc") for n in ET.parse(sys.argv[1]).iter("node")]
    print("on the screen:", " | ".join(w for w in words if w)[:600])
except Exception as problem:
    print("the screen could not be read:", problem)
PY
}

log "installing"
adb install -r "$apk" || exit 1
adb shell wm size
adb shell wm density
# A GIF for the app to make a character from, where the phone's file picker will find it.
adb push tests/fixtures/external_encoder.gif /sdcard/Download/smoke_buddy.gif > /dev/null
adb shell content call --method scan_volume --uri content://media --arg external_primary > /dev/null 2>&1 || true
# The app fills the screen, and the first time any app does, Android lays a "Viewing full
# screen" tip over it that swallows the first touch. Say it has been seen.
adb shell settings put secure immersive_mode_confirmations confirmed
adb logcat -c
adb logcat -s godot:V > "$out/app-log.txt" 2> /dev/null &
collector=$!
# What Android itself says about apps that hang, are closed or die, kept from the start: by the
# end of a slow run the phone's whole log has started over, and these lines are gone from it.
adb logcat -s ActivityManager:I lowmemorykiller:I > "$out/system-log.txt" 2> /dev/null &
watcher=$!
# How busy the phone is, and how much memory it has left, on one line.
phone_state() {
  echo "load $(adb shell cat /proc/loadavg 2> /dev/null | tr -d '\r' | cut -d' ' -f1-3);" \
    "$(adb shell cat /proc/meminfo 2> /dev/null | tr -d '\r' | grep -E '^(MemTotal|MemAvailable):' | tr -s ' ' | paste -sd' ' -)"
}
# When a step failed, what the phone has to say about it: what Android found not responding
# and what was using the processor at the time, what it closed or what died, and how much
# memory and storage are left. (Its whole log is in the artifact, as logcat.txt.)
phone_report() {
  log "what the phone says about it"
  phone_state
  adb shell df -h /data 2> /dev/null | tr -d '\r' | tail -1
  echo "the APK is $(($(stat -c %s "$apk") / 1048576)) MB"
  echo "-- what Android found not responding, and what was busy then (the first two)"
  grep -m 2 -A 26 -F "ANR in " "$out/system-log.txt" | sed -E 's/^.*ActivityManager: //' | head -60
  echo "-- what was closed, or died (the last twenty)"
  grep -E "Killing [0-9]+:|has died|Force stopping|lowmemorykiller" "$out/system-log.txt" | sed -E 's/^.* [IWE] //' | tail -20
}

# An emulated phone with no graphics card is slow, and Android sometimes offers to close an
# app that is taking its time. For the app itself, say "Wait": the test needs it. For another
# app (often the home screen), say "Close app": a wedged Pixel Launcher would otherwise put its
# box up again every few seconds, over the file picker and the Back button. There can be more
# than one box, one behind the other, and one can take a moment to go, so this looks again
# until none is left.
patience() {
  local round
  for round in 1 2 3 4; do
    adb shell uiautomator dump /sdcard/ui.xml > /dev/null 2>&1
    if ! adb shell cat /sdcard/ui.xml 2> /dev/null | grep -q "isn't responding"; then
      return 0
    fi
    if adb shell cat /sdcard/ui.xml 2> /dev/null | grep -q -F "Pocket Buddies"; then
      echo "(Android says Pocket Buddies isn't responding: choosing Wait)"
      tap_text "Wait" "wait-$1-$round" || true
    else
      echo "(Android says something isn't responding (not the app): choosing Close app)"
      tap_text "Close app" "close-$1-$round" || true
    fi
    sleep 3
  done
}
# Presses the button called $1 and waits up to $3 seconds for the app to log $2. A touch can be
# swallowed by one of Android's own boxes (see patience), so when the app says nothing, whatever
# is in the way is dealt with and the button is pressed again: three tries in all. (A touch that
# did arrive is logged well within the wait, so a switch is never flipped twice.)
press_until() {
  local try
  for try in 1 2 3; do
    press "$1" || return 1
    wait_for "$2" "$3" && return 0
    echo "(the app did not answer that touch: try $try of 3)"
    patience "retry-$try"
  done
  return 1
}

# A phone that has only just been switched on for the first time in its life is busy with
# itself, and that is when Android's own home screen is slowest to answer and the boxes above
# come thickest. Give it up to two minutes to get through what it has queued.
log "letting the phone settle"
phone_state
timeout 120 adb shell am wait-for-broadcast-idle 2> /dev/null | tail -1
phone_state
# Its queue being empty is not the phone being ready. For a minute or two after its first start
# it is still as busy as it gets (a load of 17 to 24 on these runners), and an app started then
# has met a home screen that stopped answering, with one "isn't responding" box after another
# swallowing the touches meant for the app: on main as on any branch. So wait until the phone has
# calmed down (the load of the last minute under $calm), four minutes at most, and answer any
# box that is up before the app is started.
calm=6
for _ in $(seq 1 24); do
  load=$(adb shell cat /proc/loadavg 2> /dev/null | tr -d '\r' | cut -d' ' -f1 | cut -d. -f1)
  if [ -n "$load" ] && [ "$load" -lt "$calm" ]; then
    break
  fi
  sleep 10
done
patience settle
phone_state

log "starting the app"
adb shell am start -W -n $pkg/com.godot.game.GodotAppLauncher
if ! wait_for 'button "Settings" at ' 240; then
  echo "FAIL  the app did not get as far as showing its room"
  failed=1
fi
sleep 8  # the mate drops in and settles
patience room
shot 1-room
check "the room is shown, scaled for the phone's screen" "Room "
app_log | grep -F "Room " | tail -1
if [ -z "$(adb shell pidof $pkg)" ]; then
  echo "FAIL  the app is not running"
  failed=1
fi

log "opening Settings"
press_until "Settings" "Settings opened" 30
wait_for 'Settings button "Close" at ' 20
sleep 3
patience settings
shot 2-settings
check "the Settings button opens the Settings page" "Settings opened"
check "the page has a Close button" 'Settings button "Close" at '
check "and says where characters are added from" 'Settings button "Add a character from a file..." at '
app_log | grep -E "Settings (button|page shows)" | sed -E 's/.*(Settings (button|page shows))/  \1/'

log "flipping a switch"
press_until "Wander around" "Setting wander is now false" 20
check "a switch on the page changes the setting" "Setting wander is now false"
shot 3-switch

log "swiping the page with a finger that lands on a switch"
# Nearly all of the page is cards, and much of a card is switches. A finger that lands on a
# switch and moves scrolls the page, and the switch is not flipped (see StudioUI.let_fingers_scroll).
# The app lists where its buttons are again once the page has come to rest; "Close", at the top,
# is in every list. A swipe that one of Android's boxes took (see patience) moves nothing and
# flips nothing, so it is tried again: three tries in all.
listings_now() { app_log | grep -c -F 'Settings button "Close" at '; }
flips=$(app_log | grep -c -F "Setting wander is now")
far=$(button "Add a character from a file...")
moved=0
for try in 1 2 3; do
  xy=$(button "Wander around")
  if [ -z "$xy" ] || [ -z "$far" ] || [ "${xy#* }" -lt 700 ]; then
    echo "FAIL  the app did not say where its buttons are, or \"Wander around\" ($xy) is too near the top to swipe up from"
    failed=1
    break
  fi
  listed=$(listings_now)
  echo "swiping up by 600 from \"Wander around\" at $xy"
  adb shell input swipe "${xy% *}" "${xy#* }" "${xy% *}" $((${xy#* } - 600)) 800
  for _ in $(seq 1 15); do
    [ "$(listings_now)" -gt "$listed" ] && break
    sleep 1
  done
  # (The page glides on for a moment after the finger is lifted: wait until it has stopped.)
  while [ "$(listings_now)" -gt "$listed" ]; do
    listed=$(listings_now)
    sleep 2
  done
  after=$(button "Add a character from a file...")
  moved=$((${far#* } - ${after#* }))
  [ "$moved" -gt 0 ] && break
  echo "(the page did not move: try $try of 3)"
  patience "swipe-$try"
done
shot 3b-swiped
if [ "$moved" -gt 400 ]; then
  echo "ok    a swipe that starts on a switch scrolls the page (by $moved pixels)"
else
  echo "FAIL  a swipe that starts on a switch did not scroll the page (it moved by $moved pixels)"
  failed=1
fi
if [ "$(app_log | grep -c -F "Setting wander is now")" -eq "$flips" ]; then
  echo "ok    and does not flip the switch"
else
  echo "FAIL  the swipe flipped the switch: $(app_log | grep -F "Setting wander is now" | tail -1)"
  failed=1
fi

log "adding a character with the phone's file picker"
# The window Android has in front, as "package/activity" (or nothing).
in_front() {
  adb shell dumpsys window 2> /dev/null | tr -d '\r' | grep -m1 mCurrentFocus |
    sed -n -E 's/.*mCurrentFocus=Window\{[^ ]+ [^ ]+ ([^}]*)\}.*/\1/p'
}
# The window in front, if it is neither the app, one of Android's "isn't responding" boxes, nor
# the home screen (a launcher that comes back to the front is not the picker):
# the file picker, which is Android's own.
picker_in_front() {
  local window
  window=$(in_front)
  if [ -n "$window" ] && ! echo "$window" | grep -q -F -e "$pkg" -e "Not Responding" -e "launcher" -e "Launcher"; then
    echo "$window"
  fi
}
# The button can be pressed again if the picker did not come (one of Android's boxes may have
# taken the touch, see patience), but only with the app in front: never into a picker that came
# late.
picker=""
for try in 1 2 3; do
  patience "picker-$try"
  picker=$(picker_in_front)
  [ -n "$picker" ] && break
  press "Add a character from a file..." || break
  for _ in $(seq 1 30); do
    picker=$(picker_in_front)
    [ -n "$picker" ] && break 2
    sleep 1
  done
  echo "(the phone's file picker did not open after that touch: try $try of 3)"
done
sleep 3
shot 4-picker
if [ -z "$picker" ]; then
  echo "FAIL  the phone's file picker did not open (in front: $(in_front))"
  failed=1
else
  echo "ok    the button opens the phone's file picker ($picker)"
  # It opens on "Recent", which is empty on a new phone: go to Downloads, then the file.
  picked=0
  for try in 1 2 3; do
    if tap_text "smoke_buddy.gif" "file-$try"; then
      picked=1
      break
    fi
    screen_says "$out/ui-file-$try.xml"
    tap_text "Show roots" "roots-$try" || tap_text "Open navigation drawer" "drawer-$try" || true
    sleep 2
    tap_text "Downloads" "downloads-$try" || true
    sleep 3
  done
  shot 5-picked
  if [ "$picked" = 1 ]; then
    echo "ok    smoke_buddy.gif is chosen in the picker"
    wait_for "The mate is now smoke-buddy" 60
    sleep 2
    shot 6-added
    check "the GIF became a character" "Added Smoke Buddy"
    check "and the mate turned into it" "The mate is now smoke-buddy"
    app_log | grep -E "Added |Could not add" | tail -3
  else
    echo "FAIL  smoke_buddy.gif was not found in the phone's file picker"
    failed=1
    # Back closes the picker, which is in front (checked, so that Back does not close the
    # Settings page instead).
    if [ -n "$(picker_in_front)" ]; then
      adb shell input keyevent KEYCODE_BACK
      sleep 2
    fi
  fi
fi

log "closing Settings with the Back button"
# One of Android's own boxes takes a key as readily as a touch (see patience), so Back gets the
# three tries the buttons have. A second Back is never sent to a page that has closed (it would
# close the app): a Back that reached the app is logged well within the wait, and the log is
# looked at again before each press, because the Back for the picker above closes the page
# instead when one of Android's boxes hid that the picker was not open.
for try in 1 2 3; do
  patience "back-$try"
  app_log | grep -q -F "Settings closed" && break
  adb shell input keyevent KEYCODE_BACK
  wait_for "Settings closed" 30 && break
  echo "(the app did not answer Back: try $try of 3)"
done
sleep 2
shot 7-closed
check "Back closes the Settings page" "Settings closed"
if [ -z "$(adb shell pidof $pkg)" ]; then
  echo "FAIL  the app stopped running"
  failed=1
else
  echo "ok    the app is still running"
fi


# ---- A reminder as a notification ---------------------------------------------------------------
# A phone does not run an app that is out of sight, so a reminder that comes due then is put up
# by Android as a notification (app/phone_notifications.gd, native/phone_notify), and tapping it
# opens the app, where a mate says it. Tried here from end to end: a timer is put in the app's
# reminders, the app is started and sent to the background, the notification comes, and a tap
# on it brings the app back with the reminder held up.
log "a reminder as a notification"
receiver=com.friendlyuser.buddynotify.NotifyReceiver
adb shell pm grant $pkg android.permission.POST_NOTIFICATIONS
adb shell am force-stop $pkg
kill "$collector" "$watcher" 2> /dev/null || true
# The app's own files are its own: only the phone's root user can put one there. (An emulated
# phone without Google Play lets adb be root; adb starts again as it changes.)
adb root > /dev/null 2>&1
sleep 5
adb wait-for-device
files=/data/data/$pkg/files
owner=$(adb shell stat -c %U:%G "$files" | tr -d '\r')
wait_s=300
due=$(($(adb shell date +%s | tr -d '\r') + wait_s))
# (As ReminderBook saves it: a timer's "due" is the moment it rings, in UTC.)
printf '{"version": 1, "next_id": 2, "reminders": [{"id": "r1", "kind": "timer", "title": "Smoke tea", "minutes": 4, "repeat": false, "due": %s}]}\n' "$due" > "$out/reminders.json"
adb push "$out/reminders.json" "$files/reminders.json" > /dev/null
adb shell chown "$owner" "$files/reminders.json"
adb shell restorecon "$files/reminders.json"
adb shell ls -la "$files/reminders.json"
adb logcat -T 1 -s godot:V >> "$out/app-log.txt" 2> /dev/null &
collector=$!
adb logcat -T 1 -s ActivityManager:I lowmemorykiller:I >> "$out/system-log.txt" 2> /dev/null &
watcher=$!
echo "== the app is started again, with a timer due in $wait_s seconds" >> "$out/app-log.txt"

adb shell am start -W -n $pkg/com.godot.game.GodotAppLauncher
wait_for "Reminders can be shown as notifications" 240
check "the notification library is in the app, and the app reaches it" "Reminders can be shown as notifications"
sleep 10
patience notify-start
left=$((due - $(adb shell date +%s | tr -d '\r')))
echo "the timer is due in $left seconds"
if [ "$left" -lt 20 ]; then
  echo "FAIL  the app took so long to start that the timer came due with the app in front: nothing to notify of"
  failed=1
fi
adb shell input keyevent KEYCODE_HOME
wait_for "Reminders handed to the phone to show as notifications: 1" 60
check "sent to the background, the app hands its reminder to the phone" "Reminders handed to the phone to show as notifications: 1"
sleep 3
if adb shell dumpsys alarm | tr -d '\r' | grep -F "com.friendlyuser.buddynotify.SHOW" | head -3 | grep -q .; then
  echo "ok    Android has an alarm waiting for it"
else
  echo "FAIL  Android has no alarm of the notification library's waiting"
  adb shell dumpsys alarm | tr -d '\r' | grep -F -B2 -A6 "$pkg" | head -40
  failed=1
fi

# The notification comes by itself: when the timer is due, or some minutes after (Android takes
# its time with alarms of the ordinary kind).
# (Android's list of notifications names the app and the kind, "reminders"; what one says is read
# off the screen below, as a person would.)
notification_up() {
  adb shell dumpsys notification --noredact | tr -d '\r' | grep -F "NotificationRecord" | grep -F "pkg=$pkg " | grep -q -F "channel=reminders"
}
came=0
for _ in $(seq 1 78); do
  if notification_up; then
    came=1
    break
  fi
  sleep 10
done
late=$(($(adb shell date +%s | tr -d '\r') - due))
if [ "$came" = 1 ]; then
  echo "ok    the phone puts up the notification with the app out of sight ($late seconds after the timer was due)"
else
  echo "FAIL  no notification came for the reminder ($late seconds after the timer was due)"
  adb shell dumpsys notification --noredact | tr -d '\r' | grep -F -A12 "pkg=$pkg " | head -40
  adb shell dumpsys alarm | tr -d '\r' | grep -F -B2 -A6 "buddynotify" | head -30
  failed=1
fi
if [ -n "$(adb shell pidof $pkg | tr -d '\r')" ]; then
  echo "(the app's process is still there, out of sight)"
else
  echo "(the app's process is gone: the notification came without it)"
fi

# A tap on it, in the notification shade, as a finger would. The shade is asked for afresh on
# each try: asked once, it has stayed shut (the home screen was still all there four seconds
# later, and on every look after that), and a box of Android's own can be in the way of it.
tapped=0
for try in 1 2 3 4; do
  adb shell input keyevent KEYCODE_WAKEUP
  patience "shade-$try"
  adb shell cmd statusbar expand-notifications
  sleep 4
  if [ "$try" = 1 ]; then
    shot 8-notification
  fi
  if tap_text "Smoke tea" "notification-$try"; then
    tapped=1
    break
  fi
  screen_says "$out/ui-notification-$try.xml"
  adb shell cmd statusbar collapse
  sleep 3
done
if [ "$tapped" = 1 ]; then
  wait_for "A reminder is showing (timer)" 120
  sleep 5
  patience notify-back
  shot 9-reminder
  check "a tap on it brings the app back, which takes its reminders back from the phone" "Back in front: 1 of the 1 reminders handed to the phone came due meanwhile"
  check "and a mate holds up the reminder" "A reminder is showing (timer)"
  # (Which app is in front, as Android's own list of what is running has it: the window that has
  # the keys can be a moment behind after the notification shade closes.)
  in_front=""
  for _ in $(seq 1 10); do
    in_front=$(adb shell dumpsys activity activities 2> /dev/null | tr -d '\r' | grep -m1 -E "topResumedActivity|mResumedActivity")
    echo "$in_front" | grep -q -F "$pkg/" && break
    sleep 2
  done
  if echo "$in_front" | grep -q -F "$pkg/"; then
    echo "ok    the app is in front again"
  else
    echo "FAIL  the app is not in front after the tap: $in_front"
    failed=1
  fi
  if notification_up; then
    echo "FAIL  the notification is still up with the app in front"
    failed=1
  else
    echo "ok    and the notification is gone"
  fi
elif [ "$came" = 1 ]; then
  echo "FAIL  the notification is up, but was not found in the notification shade to tap"
  failed=1
  # What the phone was doing instead: whether it was awake, and which window had the keys.
  adb shell dumpsys power 2> /dev/null | tr -d '\r' | grep -m 1 -E "mWakefulness=" || true
  adb shell dumpsys window 2> /dev/null | tr -d '\r' | grep -m 2 -E "mCurrentFocus|mFocusedApp" || true
  adb shell cmd statusbar collapse
fi

adb logcat -d > "$out/logcat.txt"
kill "$collector" "$watcher" 2> /dev/null || true
log "what the app logged"
app_log | grep -E "Room |Settings (opened|closed)|Setting .* is now|The mate is now|Added |Could not add|OpenGL API|SCRIPT ERROR|Reminders (can be|handed)|Back in front|A reminder is showing|could not be handed" | tail -40
log "errors the app logged (the emulator's software graphics card is known to refuse some of Godot's shaders)"
app_log | grep -E " E godot" | grep -v -E "^\s*$" | sed -E 's/^.* E godot *: //' | sort | uniq -c | sort -rn | head -12
if app_log | grep -q -E "SCRIPT ERROR|USER SCRIPT ERROR"; then
  echo "FAIL  a script error was logged"
  failed=1
fi
if grep -q -E "FATAL EXCEPTION|Fatal signal" "$out/logcat.txt" && grep -E "FATAL EXCEPTION|Fatal signal" -A6 "$out/logcat.txt" | grep -q "$pkg\|godot"; then
  echo "FAIL  the app crashed"
  grep -E "FATAL EXCEPTION|Fatal signal" -A12 "$out/logcat.txt" | head -40
  failed=1
fi

if [ "$failed" = 0 ]; then
  echo "The Android build works."
else
  phone_report
  echo "The Android build has problems (see FAIL above)."
fi
exit $failed
