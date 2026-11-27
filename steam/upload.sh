#!/bin/sh
# ============================================================================================
#  Uploads the Windows, Linux and macOS builds to Steam with SteamPipe (steamcmd).
# ============================================================================================
#
#  1. Make the builds (the CI "Build" workflow, or Godot's Project > Export), then put them in
#     steam/content/ the way the depots should see them:
#        steam/content/windows/   BuddyStudioDesktop.exe, BuddyStudioDesktop.pck, ...
#        steam/content/linux/     BuddyStudioDesktop.x86_64, BuddyStudioDesktop.pck, ...
#        steam/content/macos/     BuddyStudioDesktop.app
#     "sh steam/upload.sh --unpack DIR" does that from the downloaded CI packages in DIR
#     (BuddyStudioDesktop-windows-x86_64.zip, -linux-x86_64.tar.gz and -macos.zip).
#  2. Install steamcmd (https://developer.valvesoftware.com/wiki/SteamCMD) and log in once by
#     hand, so Steam Guard knows the computer:  steamcmd +login YOUR_BUILD_ACCOUNT +quit
#  3. Run, with your own numbers from Steamworks (App Admin > SteamPipe > Depots):
#        STEAM_APP_ID=1234560 STEAM_DEPOT_WINDOWS=1234561 STEAM_DEPOT_LINUX=1234562 \
#        STEAM_DEPOT_MACOS=1234563 STEAM_USERNAME=YOUR_BUILD_ACCOUNT sh steam/upload.sh [branch]
#     A depot left unset is not uploaded. [branch] (such as "beta") is a branch made in
#     Steamworks to put the build live on at once; without it the build is only uploaded, and
#     is put live from Steamworks > SteamPipe > Builds. The default branch is never set live from
#     here: that is a decision to make in Steamworks.
#     PREVIEW=1 checks everything without uploading.
#
#  Use a Steam account made only for uploading builds, with no rights but these.
# ============================================================================================
set -eu
here=$(cd "$(dirname "$0")" && pwd)
content="$here/content"

if [ "${1:-}" = "--unpack" ]; then
	from=${2:?"--unpack needs the folder holding the downloaded packages"}
	rm -rf "$content"
	mkdir -p "$content/windows" "$content/linux" "$content/macos"
	unzip -q "$from"/*-windows-x86_64.zip -d "$content/windows"
	tar -xzf "$from"/*-linux-x86_64.tar.gz -C "$content/linux"
	unzip -q "$from"/*-macos.zip -d "$content/macos"
	ls -la "$content"/*
	exit 0
fi

: "${STEAM_APP_ID:?Set STEAM_APP_ID to the game's App ID}"
branch=${1:-}
if [ "$branch" = "default" ]; then
	echo "Put builds live on the default branch from Steamworks > SteamPipe > Builds, not from here." >&2
	exit 1
fi

depots=""
for os in windows linux macos; do
	id=$(eval "echo \${STEAM_DEPOT_$(echo $os | tr a-z A-Z):-}")
	[ -z "$id" ] && continue
	if [ ! -d "$content/$os" ] || [ -z "$(ls -A "$content/$os")" ]; then
		echo "Depot $id: $content/$os is empty; put the $os build there first." >&2
		exit 1
	fi
	depots="$depots		\"$id\"
		{
			\"FileMapping\"
			{
				\"LocalPath\"	\"$os/*\"
				\"DepotPath\"	\".\"
				\"Recursive\"	\"1\"
			}
			\"FileExclusion\"	\"*.pdb\"
		}
"
done
[ -z "$depots" ] && { echo "Set at least one of STEAM_DEPOT_WINDOWS, STEAM_DEPOT_LINUX, STEAM_DEPOT_MACOS." >&2; exit 1; }

version=$(sed -n 's/^config\/version="\(.*\)"/\1/p' "$here/../project.godot")
mkdir -p "$here/build" "$here/output"
STEAM_APP_ID="$STEAM_APP_ID" DESCRIPTION="${DESCRIPTION:-$version $(date +%Y-%m-%d)}" \
CONTENT_ROOT="$content" BUILD_OUTPUT="$here/output" SET_LIVE="$branch" PREVIEW="${PREVIEW:-0}" DEPOTS="$depots" \
	python3 -c 'import os,string,sys; sys.stdout.write(string.Template(open(sys.argv[1]).read()).safe_substitute(os.environ))' \
	"$here/app_build.vdf.template" | grep -v '^//' > "$here/build/app_build.vdf"
cat "$here/build/app_build.vdf"

: "${STEAM_USERNAME:?Set STEAM_USERNAME to the build account}"
steamcmd +login "$STEAM_USERNAME" +run_app_build "$here/build/app_build.vdf" +quit
