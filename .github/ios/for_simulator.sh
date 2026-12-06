#!/usr/bin/env bash
# Makes a copy of the app Xcode built for iPhone that a simulated iPhone will run.
# Run by .github/workflows/mobile.yml, on a Mac.
#
#   bash .github/ios/for_simulator.sh path/to/BuddyStudioDesktop.app path/to/copy.app
#
# Why not build the app for the simulator, as Xcode would? The pieces Godot 4.8 ships for the
# simulator do not fit together: Godot's own library there is for Intel processors only, and
# the AccessKit library it needs is for Apple's only, so neither kind links.
#
# A simulated iPhone on a Mac with an Apple processor runs the same machine code as a real
# one. What stops it taking the real app is a label: each program says which system it was
# built for, and this one says "iOS", where the simulator wants "iOS Simulator". This script
# changes that label in the copy (vtool comes with Xcode), says the same in Info.plist, and
# signs the copy for this Mac alone ("ad hoc"), which the changed program needs to start.
#
# The copy is for the try only. It is the code a phone would run, started on the simulator's
# iOS: closer to the phone than a simulator build would be, but still not a phone.
set -euo pipefail

from=$1
to=$2

if [ "$(uname -m)" != "arm64" ]; then
  echo "This needs a Mac with an Apple processor: the app is built for one, and this Mac is $(uname -m)." >&2
  exit 1
fi

rm -rf "$to"
mkdir -p "$(dirname "$to")"
cp -R "$from" "$to"

changed=0
while IFS= read -r -d '' file; do
  # Programs and libraries only: lipo knows no other kind of file.
  xcrun lipo -archs "$file" > /dev/null 2>&1 || continue
  built="$(xcrun vtool -show-build "$file")"
  system="$(echo "$built" | awk '$1 == "platform" {print $2; exit}')"
  oldest="$(echo "$built" | awk '$1 == "minos" {print $2; exit}')"
  kit="$(echo "$built" | awk '$1 == "sdk" {print $2; exit}')"
  if [ -z "$oldest" ] || [ -z "$kit" ]; then
    echo "Could not read which system ${file#"$to"/} was built for:" >&2
    echo "$built" >&2
    exit 1
  fi
  xcrun vtool -set-build-version iossim "$oldest" "$kit" -replace -output "$file.relabelled" "$file"
  # (Written over the file, so that it stays a program that may be run.)
  cat "$file.relabelled" > "$file"
  rm "$file.relabelled"
  echo "${file#"$to"/}: was for $system (iOS $oldest or newer); now for $(xcrun vtool -show-build "$file" | awk '$1 == "platform" {print $2; exit}')"
  changed=$((changed + 1))
done < <(find "$to" -type f -print0)

if [ "$changed" -eq 0 ]; then
  echo "Found no program in $from" >&2
  exit 1
fi

plutil -replace CFBundleSupportedPlatforms -json '["iPhoneSimulator"]' "$to/Info.plist"
plutil -replace DTPlatformName -string iphonesimulator "$to/Info.plist"
codesign --force --sign - --timestamp=none "$to"
echo "Made $to"
