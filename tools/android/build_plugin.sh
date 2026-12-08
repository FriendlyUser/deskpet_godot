#!/usr/bin/env bash
# Builds the app's Android plugin library from android_plugin/ and puts it where Godot's
# Android export looks for it (addons/pocket_buddies_android/bin/).
#
# Run by CI before an Android export (build.yml and mobile.yml). Needs a JDK 17 and the
# Android SDK; Gradle comes with the project (android_plugin/gradlew).
set -euo pipefail
cd "$(dirname "$0")/../.."

if [ -f android_plugin/gradlew ]; then
  (cd android_plugin && bash gradlew assembleRelease)
elif command -v gradle > /dev/null 2>&1; then
  gradle -p android_plugin assembleRelease
else
  echo "No Gradle found (android_plugin/gradlew is missing, and there is no gradle)." >&2
  exit 1
fi

mkdir -p addons/pocket_buddies_android/bin
cp android_plugin/build/outputs/aar/*-release.aar addons/pocket_buddies_android/bin/PocketBuddiesAndroid-release.aar
ls -la addons/pocket_buddies_android/bin
