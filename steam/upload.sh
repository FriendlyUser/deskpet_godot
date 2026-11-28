#!/bin/sh
# ============================================================================================
#  Uploads the Windows, Linux and macOS builds to Steam with SteamPipe (steamcmd).
# ============================================================================================
#
#  No API key is involved: SteamPipe logs in as a Steam account (a "build account", see
#  docs/STEAM.md, Step 4), with its password and Steam Guard the first time only.
#
#  1. Make the builds (the CI "Build" workflow, or Godot's Project > Export), then put them in
#     steam/content/ the way the depots should see them:
#        steam/content/windows/   BuddyStudioDesktop.exe, BuddyStudioDesktop.pck, ...
#        steam/content/linux/     BuddyStudioDesktop.x86_64, BuddyStudioDesktop.pck, ...
#        steam/content/macos/     BuddyStudioDesktop.app
#     "sh steam/upload.sh --unpack DIR" does that from the downloaded CI packages in DIR
#     (BuddyStudioDesktop-windows-x86_64.zip, -linux-x86_64.tar.gz and -macos.zip).
#  2. Get steamcmd, either way:
#     - the Steamworks SDK from https://partner.steamgames.com/downloads/list (sign in to
#       Steamworks), unzipped here, so that steam/sdk/tools/ContentBuilder/ exists. Its steamcmd
#       is used. (steam/sdk/ is in .gitignore: only Valve's runtime libraries may be shipped,
#       and GodotSteam already has those.) Or set STEAMWORKS_SDK to where it is unzipped.
#     - or steamcmd on its own (https://developer.valvesoftware.com/wiki/SteamCMD), on the PATH
#       or named by STEAMCMD.
#  3. Log in once, so Steam Guard knows this computer (it asks for the password and a code):
#        STEAM_USERNAME=YOUR_BUILD_ACCOUNT sh steam/upload.sh --login
#     It then says where steamcmd keeps the login, and how to give it to the automatic build.
#  4. Run, with your own numbers from Steamworks (App Admin > SteamPipe > Depots):
#        STEAM_APP_ID=1234560 STEAM_DEPOT_WINDOWS=1234561 STEAM_DEPOT_LINUX=1234562 \
#        STEAM_DEPOT_MACOS=1234563 STEAM_USERNAME=YOUR_BUILD_ACCOUNT sh steam/upload.sh [branch]
#     A depot left unset is not uploaded. [branch] (such as "beta") is a branch made in
#     Steamworks to put the build live on at once; without it the build is only uploaded, and
#     is put live from Steamworks > SteamPipe > Builds. The default branch is never set live from
#     here (Steam does not allow it): that is a decision to make in Steamworks.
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

# steamcmd: STEAMCMD, else the one on the PATH, else the Steamworks SDK's (steam/sdk, or
# STEAMWORKS_SDK). Prints nothing if there is none.
find_steamcmd() {
	if [ -n "${STEAMCMD:-}" ]; then
		echo "$STEAMCMD"
		return
	fi
	if command -v steamcmd > /dev/null 2>&1; then
		command -v steamcmd
		return
	fi
	builder="${STEAMWORKS_SDK:-$here/sdk}/tools/ContentBuilder"
	case "$(uname -s)" in
		Linux) tool="$builder/builder_linux/steamcmd.sh" ;;
		Darwin) tool="$builder/builder_osx/steamcmd.sh" ;;
		*) tool="$builder/builder/steamcmd.exe" ;;
	esac
	if [ -f "$tool" ]; then
		# Unzipping can lose the "may run" mark of the program the script starts.
		chmod +x "$(dirname "$tool")/steamcmd" "$(dirname "$tool")/linux32/steamcmd" 2> /dev/null || true
		echo "$tool"
	fi
}

steamcmd_path=$(find_steamcmd)
run_steamcmd() {
	if [ -z "$steamcmd_path" ]; then
		echo "No steamcmd. Download the Steamworks SDK from https://partner.steamgames.com/downloads/list" >&2
		echo "and unzip it into $here (making $here/sdk), install steamcmd" >&2
		echo "(https://developer.valvesoftware.com/wiki/SteamCMD), or set STEAMCMD to it." >&2
		exit 1
	fi
	case "$steamcmd_path" in
		*.sh) bash "$steamcmd_path" "$@" ;;
		*) "$steamcmd_path" "$@" ;;
	esac
}

if [ "${1:-}" = "--login" ]; then
	: "${STEAM_USERNAME:?Set STEAM_USERNAME to the build account}"
	run_steamcmd +login "$STEAM_USERNAME" +quit
	# Where steamcmd keeps the login: the automatic build's STEAM_CONFIG_VDF.
	for vdf in "$(dirname "$steamcmd_path")/config/config.vdf" "$HOME/Steam/config/config.vdf" \
			"$HOME/.steam/steam/config/config.vdf" "$HOME/.local/share/Steam/config/config.vdf" \
			"$HOME/Library/Application Support/Steam/config/config.vdf"; do
		if [ -f "$vdf" ]; then
			echo
			echo "steamcmd keeps the login in: $vdf"
			echo "For the automatic build, store it and the account name as secrets, for example with"
			echo "GitHub's command-line tool (add --env steam to both to keep them in the \"steam\""
			echo "environment instead; see docs/STEAM.md):"
			echo "  base64 < \"$vdf\" | gh secret set STEAM_CONFIG_VDF"
			echo "  gh secret set STEAM_USERNAME --body \"$STEAM_USERNAME\""
			echo "The file lets anyone who has it upload builds as that account: never commit it."
			exit 0
		fi
	done
	echo "steamcmd's config/config.vdf was not found; look in steamcmd's own folder." >&2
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
run_steamcmd +login "$STEAM_USERNAME" +run_app_build "$here/build/app_build.vdf" +quit
