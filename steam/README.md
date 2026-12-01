# Steam files

Everything for putting the app on Steam that is not part of the game itself. Godot ignores this
folder (it has a `.gdignore`), so none of it ends up in a build. The whole story is in
[docs/STEAM.md](../docs/STEAM.md).

| File | What it is |
| --- | --- |
| `upload.sh` | Uploads the Windows, Linux and macOS builds with SteamPipe (steamcmd). `--login` logs the build account in once (Steam Guard) and prints how to store it for the automatic build. The top of the file says how. No API key is involved. |
| `app_build.vdf.template` | The SteamPipe build script `upload.sh` fills in. |
| `rich_presence/*.vdf` | The texts friends see ("Dancing the Moonwalk with Kori"), one file per language (english, schinese, tchinese, japanese, koreana, german, spanish, latam, french). Upload them in Steamworks > Community > Rich Presence. |
| `achievement_icons/` | A 256 x 256 icon for every achievement, named by its API name. Made by `godot --headless -s tools/steam/make_achievement_icons.gd`. |

`upload.sh` writes `build/` and `output/`, and expects the builds in `content/`. It uses the
steamcmd of the Steamworks SDK if you unzip that here as `sdk/` (from
[Steamworks downloads](https://partner.steamgames.com/downloads/list)). All four are in
`.gitignore`. GodotSteam itself is in `addons/godotsteam/` (see
`tools/steam/get_godotsteam.sh`).
