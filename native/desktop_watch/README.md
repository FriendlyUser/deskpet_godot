# DesktopWatch (GDExtension)

A small C++ library that tells Buddy Studio Desktop what the rest of the desktop is doing:

- **Is a full-screen game or video in front?** The mates on that screen step aside until it
  closes (`app/fullscreen_watch.gd`).
- **Is the computer on battery?** The app then draws at most 30 frames a second (Windows; Linux
  and macOS are asked from GDScript, in `app/desktop_info.gd`).
- **The desktop's interface scale** on X11 (`Xft.dpi`), where Godot only knows the screens' DPI.
- **Per-monitor DPI awareness on Windows.** Godot (4.7 and 4.8) asks Windows for "system" DPI awareness,
  so on a second screen with another scale Windows stretches (blurs) the app's windows and
  reports the main screen's DPI for every screen. The library asks for per-monitor (v2)
  awareness first, while Godot is starting and before it opens a window. Switch it off with the
  project setting `desktop_watch/per_monitor_dpi = false`, or by starting the program with
  the environment variable `DESKTOP_WATCH_DPI=system`. It never touches the Godot editor.

## What it does not do

It only ever *asks*, with the ordinary read-only calls any program may make about the desktop,
and the app asks about once a second (polling):

| Windows | Linux (X11) |
| --- | --- |
| `GetForegroundWindow`, `GetWindowRect`, `GetWindowLongW`, `IsZoomed`, `MonitorFromWindow`, `GetMonitorInfoW`, `EnumDisplayMonitors`, `GetWindowThreadProcessId`, `SHQueryUserNotificationState`, `GetSystemPowerStatus` | `_NET_ACTIVE_WINDOW`, `_NET_WM_STATE`, `_NET_WM_PID`, `_NET_WM_WINDOW_TYPE`, `XGetWindowAttributes`, `XTranslateCoordinates`, `Xft.dpi` |

No hooks (`SetWindowsHookEx` or the like), no DLL injection, nothing written to or read from
another program's memory, no input captured. Anti-cheat software watches for those; a desktop
buddy has no need for them. Xlib is opened with `dlopen`, so the Linux library loads even
where there is no X11 (it then answers "cannot tell").

There is no macOS build: a full-screen app on a Mac has a Space of its own, where the mates are
not shown anyway. The app works without the library (it checks
`ClassDB.class_exists("DesktopWatch")`), so a missing build only switches those features off.

## Building

The libraries in `addons/desktop_watch/bin/` are committed, so the project runs without
building anything. To rebuild them (after changing `src/`):

```bash
sh get_godot_cpp.sh                                              # once: godot-cpp, pinned
pip install scons ziglang                                        # once
scons platform=linux target=template_release zig=yes            # needs libx11-dev
scons platform=windows target=template_release use_mingw=yes    # from Linux, needs mingw-w64
```

**Linux: build with `zig=yes`.** It compiles with Zig's toolchain for glibc 2.28, the same
old glibc Godot's own Linux builds need, so the library loads on older distributions and in
Steam's Linux runtime. A plain build (without `zig=yes`) needs the glibc of the machine it was
built on (2.38 on Ubuntu 24.04, say), and would not load on anything older: the app would then
carry on without it. The Linux library exports only its entry point (`exports.map`) and stays
loaded until the program exits (`-z nodelete`), so its C++ runtime's clean-up never runs after
it has been unloaded. The automatic build checks both.

On Windows with Visual Studio, `scons platform=windows target=template_release`. One library
per platform serves the editor, debug and release builds (it has no editor features). The
automatic build (`.github/workflows/build.yml`, job "Native library") builds both on every push
to check they still compile, and loads the Windows one in Godot's Windows build.

Licenses: `addons/desktop_watch/LICENSES.txt` (godot-cpp's MIT license, and the MinGW-w64 and
GCC runtime notices for the Windows build). It ships with every desktop build and is shown on
the app's "Open-source licenses" help page.
