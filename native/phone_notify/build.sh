#!/usr/bin/env bash
# Builds the Android notification library, addons/phone_notify.aar, from the source here.
#
#   bash native/phone_notify/build.sh            # writes addons/phone_notify.aar
#   bash native/phone_notify/build.sh --check    # builds it elsewhere, and says whether the one
#                                                # in addons/ has the same classes and files
#
# It needs a JDK (javac) and Android's own library to build against: android.jar of the newest
# platform under $ANDROID_HOME (or $ANDROID_SDK_ROOT), or the jar $ANDROID_JAR names.
#
# Godot's Gradle build takes every .aar that lies directly in addons/ into the app
# (see export_presets.cfg, gradle_build/use_gradle_build), with what its AndroidManifest.xml
# declares. The library is committed, so that an export from the editor needs none of this; the
# everyday build makes it again and checks that it is what the source here gives (--check).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
out="$root/addons/phone_notify.aar"
check=0
if [ "${1:-}" = "--check" ]; then
  check=1
fi

jar="${ANDROID_JAR:-}"
if [ -z "$jar" ]; then
  sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
  if [ -n "$sdk" ]; then
    jar=$(ls "$sdk"/platforms/android-*/android.jar 2> /dev/null | sort -V | tail -1 || true)
  fi
fi
if [ -z "$jar" ] || [ ! -f "$jar" ]; then
  echo "No android.jar to build against: set ANDROID_HOME to an Android SDK with a platform, or ANDROID_JAR to the jar." >&2
  exit 1
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/classes"
# (Built for Java 11, which every Android this app runs on understands once it is in an app.)
javac --release 11 -Xlint:-options -cp "$jar" -d "$work/classes" "$here"/src/com/friendlyuser/buddynotify/*.java
built="$work/phone_notify.aar"
python3 "$here/pack.py" "$here" "$work/classes" "$built"

if [ "$check" = 1 ]; then
  if [ ! -f "$out" ]; then
    echo "addons/phone_notify.aar is not there: run native/phone_notify/build.sh" >&2
    exit 1
  fi
  python3 "$here/pack.py" --describe "$built" > "$work/built.txt"
  python3 "$here/pack.py" --describe "$out" > "$work/kept.txt"
  if ! diff -u "$work/kept.txt" "$work/built.txt"; then
    echo "addons/phone_notify.aar is not what native/phone_notify gives now: run native/phone_notify/build.sh and commit it" >&2
    exit 1
  fi
  echo "addons/phone_notify.aar is what native/phone_notify gives ($(wc -l < "$work/built.txt") lines compared)."
else
  cp "$built" "$out"
  echo "Wrote $out ($(stat -c %s "$out" 2> /dev/null || stat -f %z "$out") bytes)"
fi
