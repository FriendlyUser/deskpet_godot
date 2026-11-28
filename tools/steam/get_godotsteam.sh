#!/bin/sh
# ============================================================================================
#  Puts GodotSteam, the add-on that connects Godot to Steam, in addons/godotsteam/.
# ============================================================================================
#
#  GodotSteam is MIT-licensed and comes with Valve's Steamworks API libraries (steam_api64.dll,
#  libsteam_api.so, libsteam_api.dylib), which games may ship. This fetches the version below
#  from GodotSteam's own releases on Codeberg, checks the download against its SHA-256, and keeps
#  only what the app ships: Windows x86_64, Linux x86_64 and macOS (universal). It leaves out the
#  Android, 32-bit and ARM Linux libraries (Steam is not on phones, and the app has no such
#  builds) and the editor's "updater" plug-in, which looks for new versions online.
#
#     sh tools/steam/get_godotsteam.sh
#
#  Then open the project in Godot once (or run: godot --headless --import) and commit
#  addons/godotsteam/. To move to a newer GodotSteam, change VERSION and SHA256 below (the
#  releases are at https://codeberg.org/godotsteam/godotsteam/releases, the "-gde" ones), run
#  this again, and read GodotSteam's change-log for anything app/steam.gd calls.
#  Needs curl, unzip, and sha256sum (or shasum, on a Mac).
# ============================================================================================
set -eu
VERSION=4.24
SHA256=d4358888959a03f4df0c71aafbcdca8f34b8cb9d4522aa5c8454f0e9e3debbf7
URL="https://codeberg.org/godotsteam/godotsteam/releases/download/v$VERSION-gde/godotsteam-$VERSION-gdextension-plugin-4.4.zip"

root=$(cd "$(dirname "$0")/../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

echo "GodotSteam $VERSION: $URL"
curl -fSL --retry 3 -o "$work/godotsteam.zip" "$URL"
if command -v sha256sum > /dev/null; then
	sum=$(sha256sum "$work/godotsteam.zip" | cut -d' ' -f1)
else
	sum=$(shasum -a 256 "$work/godotsteam.zip" | cut -d' ' -f1)
fi
if [ "$sum" != "$SHA256" ]; then
	echo "The download is not the expected file (SHA-256 $sum, expected $SHA256). Nothing was changed." >&2
	exit 1
fi

unzip -q "$work/godotsteam.zip" -d "$work/unpacked"
src="$work/unpacked/addons/godotsteam"
dest="$root/addons/godotsteam"
rm -rf "$dest"
mkdir -p "$dest"
cp "$src/license.md" "$src/readme.md" "$dest/"
for dir in win64 linux64 osx; do
	cp -R "$src/$dir" "$dest/"
done
# The library list, without the platforms left out above.
grep -v -e '^android\.' -e '\.arm64 = ' -e 'x86_32' "$src/godotsteam.gdextension" > "$dest/godotsteam.gdextension"

echo "Done: $dest"
ls -R "$dest" | sed 's/^/  /'
