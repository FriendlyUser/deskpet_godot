// DesktopWatch: what the rest of the desktop is doing, asked politely.
//
// A desktop buddy needs to know a few things about the desktop around it: is a full-screen game
// or video in front (so the buddies get out of the way), is the computer on battery (so they
// draw less often), and how big the user wants things on each screen. Godot has no calls for
// these, so this small GDExtension asks the operating system.
//
// It only ever ASKS, with the ordinary calls any program may make about the desktop:
//   Windows: GetForegroundWindow, GetWindowRect, GetWindowLongW, IsZoomed, MonitorFromWindow,
//            GetMonitorInfo, GetWindowThreadProcessId (whose window it is),
//            SHQueryUserNotificationState, GetSystemPowerStatus, GetLastInputInfo, and, for the
//            windows the mates perch on, EnumWindows, IsWindowVisible, IsIconic, GetClassNameW,
//            GetWindowLongPtrW (the extended style: tool windows, click-through overlays) and
//            DwmGetWindowAttribute (a window's outline, and whether it is on another desktop;
//            from the dwmapi.dll Godot has loaded, or else one loaded from System32 only).
//   Linux (X11): the window manager's standard properties (_NET_ACTIVE_WINDOW, _NET_WM_STATE,
//            _NET_WM_WINDOW_TYPE, _NET_WM_PID, and for perching _NET_CLIENT_LIST_STACKING,
//            _NET_FRAME_EXTENTS, _NET_WM_DESKTOP and _NET_CURRENT_DESKTOP), GTK's
//            _GTK_FRAME_EXTENTS (the shadow round a window that draws its own title bar), the
//            windows' positions and sizes, and the Xft.dpi setting, read with Xlib, and the screen
//            saver extension's idle time (libXss, where it is installed).
// There are no hooks (no SetWindowsHookEx or SetWinEventHook), no events are asked for about other
// programs' windows, nothing is injected into other programs, and no other program's memory is
// read, so anti-cheat software has nothing to object to. Window titles and program names are never
// read either. The app polls it about once a second, and up to every frame about the one window a
// mate stands on.
//
// What it changes is in this program only: on Windows it asks for per-monitor DPI awareness
// (version 2) before Godot opens any window, so a buddy on a second screen with a different scale
// is drawn sharp instead of stretched by Windows (see register_types.cpp); and it can keep this
// program's own windows out of the taskbar (set_in_taskbar), which Godot has no way to do.

#pragma once

#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/string.hpp>

namespace godot {

class DesktopWatch : public RefCounted {
	GDCLASS(DesktopWatch, RefCounted)

protected:
	static void _bind_methods();

public:
	// The window in front: {"ok": bool (false where this cannot be asked), "window": bool (there is
	// one), "own": bool (it is this program's), "desktop": bool (it is the desktop itself),
	// "fullscreen": bool (a full-screen game or video: covers its whole screen, has no title bar),
	// "rect": Rect2i and "screen_rect": Rect2i in Godot's screen coordinates (as
	// DisplayServer.screen_get_position() uses them)}.
	static Dictionary foreground_window();
	// Windows' own "is the user busy" answer (SHQueryUserNotificationState): 1 not present, 2 busy
	// (a full-screen app), 3 a Direct3D full-screen game, 4 presenting, 5 accepts notifications,
	// 6 quiet time, 7 an app in Windows' full-screen mode. -1 where it cannot be asked.
	static int notification_state();
	// 1 on battery, 0 on mains power, -1 when it cannot be told (here; the app asks Linux and
	// macOS itself).
	static int power_source();
	// The user's interface scale for the whole desktop where the system keeps one apart from the
	// screens (X11's Xft.dpi / 96), or 0 when Godot's own per-screen answer should be used.
	static double desktop_scale();
	// True if this program was made per-monitor DPI aware (Windows; see register_types.cpp).
	static bool per_monitor_dpi();
	// "win32", "x11", or "none".
	static String backend();
	// Whether one of this program's windows (Godot's native handle for it: an HWND on Windows, an
	// X11 window id on Linux) has a button in the taskbar: 1 yes, 0 no, -1 cannot be told.
	static int in_taskbar(int64_t window);
	// Puts one of this program's windows in the taskbar (shown true) or keeps it out of it: on
	// Windows as a "tool window" (out of Alt+Tab too), on X11 with _NET_WM_STATE_SKIP_TASKBAR and
	// _NET_WM_STATE_SKIP_PAGER. Does nothing when it is that way already. False where it cannot.
	static bool set_in_taskbar(int64_t window, bool shown);
	// Seconds since the keyboard or mouse was last used, anywhere on the desktop (Windows:
	// GetLastInputInfo; X11: the screen saver extension), or -1 where it cannot be told.
	static double seconds_since_input();
	// Every window a person can see on the desktop now, the one in front first: [{"id": int (an
	// HWND on Windows, an X11 window id on Linux), "rect": Rect2i (in Godot's screen coordinates,
	// its title bar and frame included), "own": bool (it is this program's), "maximised": bool}].
	// Minimised windows, windows on another virtual desktop, tool windows, overlays that let every
	// click through (Windows), docks and panels, the desktop and the taskbar are left out. Empty
	// where this cannot be asked. For the mates to perch on (see app/perches.gd).
	static Array windows();
	// Where the window "id" (from windows()) is now: {"ok": bool (false where this cannot be
	// asked), "shown": bool (it is still there, and can be seen), "rect": Rect2i (while it is
	// there)}. Far cheaper than windows(), for following the window a mate stands on.
	static Dictionary window_rect(int64_t id);
	// The extension's version.
	static String version();
};

} // namespace godot

// Called once, before Godot creates its windows (Windows only; does nothing elsewhere).
void desktop_watch_choose_dpi_awareness();
