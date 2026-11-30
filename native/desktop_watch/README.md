# DesktopWatch (GDExtension)

A small C++ library that tells Buddy Studio Desktop what the rest of the desktop is doing:

- **Is a full-screen game or video in front?** The mates on that screen step aside until it
  closes (`app/fullscreen_watch.gd`).
- **Is the computer on battery?** The app then draws at most 30 frames a second (Windows; Linux
  and macOS are asked from GDScript, in `app/desktop_info.gd`).
- **The desktop's interface scale** on X11 (`Xft.dpi`), where Godot only knows the screens' DPI.
- **How long since the keyboard or mouse was last used**, anywhere on the desktop, for the break
  reminders (`seconds_since_input`; -1 where it cannot be told).
- **Where the other programs' windows are**, so the mates can climb onto them and sit on their
  title bars (`windows`: every window a person can see, the one in front first, its title bar and
  frame included; `window_rect`: where one of them is now, cheaply, for following the window a
  mate stands on). Minimised windows, windows on another virtual desktop, tool windows, overlays
  that let every click through, docks and panels, the desktop and the taskbar are left out.
- **Keeping the app's own windows out of the taskbar** (`set_in_taskbar`, `in_taskbar`): on
  Windows a mate's window is made a "tool window" (out of Alt+Tab too) and its button is taken off
  the taskbar; on X11 the window manager is asked for `_NET_WM_STATE_SKIP_TASKBAR`. Only windows of
  this program are touched. (Godot's mates on X11 are windows the window manager does not look
  after, which never have a button, so there it changes nothing; the app uses it on Windows.)
- **Per-monitor DPI awareness on Windows.** Godot (4.7 and 4.8) asks Windows for "system" DPI awareness,
  so on a second screen with another scale Windows stretches (blurs) the app's windows and
  reports the main screen's DPI for every screen. The library asks for per-monitor (v2)
  awareness first, while Godot is starting and before it opens a window. Switch it off with the
  project setting `desktop_watch/per_monitor_dpi = false`, or by starting the program with
  the environment variable `DESKTOP_WATCH_DPI=system`. It never touches the Godot editor.

## What it does not do

It only ever *asks*, with the ordinary read-only calls any program may make about the desktop,
and the app asks about once a second (polling), and up to every frame about the one window a
mate stands on:

| Windows | Linux (X11) |
| --- | --- |
| `GetForegroundWindow`, `GetWindowRect`, `GetWindowLongW`, `IsZoomed`, `MonitorFromWindow`, `GetMonitorInfoW`, `EnumDisplayMonitors`, `GetWindowThreadProcessId`, `GetShellWindow`, `GetDesktopWindow`, `SHQueryUserNotificationState`, `GetSystemPowerStatus`, `GetLastInputInfo`, `EnumWindows`, `IsWindow`, `IsWindowVisible`, `IsIconic`, `GetClassNameW`, `GetWindowLongPtrW` (the extended style: tool windows, click-through overlays), `DwmGetWindowAttribute` (`DWMWA_EXTENDED_FRAME_BOUNDS` while the app is per-monitor DPI aware, `DWMWA_CLOAKED`; from the dwmapi.dll Godot has loaded, found with `GetModuleHandleW`, or else loaded from System32 only with `LoadLibraryExW`) | `_NET_ACTIVE_WINDOW`, `_NET_WM_STATE`, `_NET_WM_PID`, `_NET_WM_WINDOW_TYPE`, `_NET_CLIENT_LIST_STACKING`, `_NET_CURRENT_DESKTOP`, `_NET_WM_DESKTOP`, `_NET_FRAME_EXTENTS`, `_GTK_FRAME_EXTENTS`, `_NET_SUPPORTING_WM_CHECK` (read with `XGetWindowProperty`, their names looked up once with `XInternAtoms`), `XGetWindowAttributes`, `XTranslateCoordinates`, `Xft.dpi` (`XResourceManagerString`), `XScreenSaverQueryInfo` (libXss, opened with `dlopen` where it is installed) |

What it changes is the app's own windows only: on Windows `SetWindowLongPtrW`, `SetWindowPos` and
`ITaskbarList::DeleteTab`/`AddTab` on a mate's window; on X11 a `_NET_WM_STATE` request for it (or,
while it is not showing, its own `_NET_WM_STATE` property).

No hooks (`SetWindowsHookEx`, `SetWinEventHook` or the like), no DLL injection, nothing written
to or read from another program's memory, no input captured. Anti-cheat software watches for
those; a desktop buddy has no need for them. Nor does it read window titles or program names, or
ask to be told about other programs' windows (no `XSelectInput` on them): it asks again when the
app wants to know. Xlib is opened with `dlopen`, so the Linux library loads even where there is
no X11 (it then answers "cannot tell").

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
to check they still compile, checks that the committed ones are the source's version
(`DESKTOP_WATCH_VERSION`), and loads the Windows one in Godot's Windows build. Its "Tests" job
checks `windows()` and `window_rect()` against real windows, in a virtual screen with openbox
(`tests/desktop/windows_check.gd`).

Licenses: `addons/desktop_watch/LICENSES.txt` (godot-cpp's MIT license, and the MinGW-w64 and
GCC runtime notices for the Windows build). It ships with every desktop build and is shown on
the app's "Open-source licenses" help page.
