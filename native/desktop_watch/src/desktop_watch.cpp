// DesktopWatch: see desktop_watch.h for what it is and what it does (and does not) do.

#include "desktop_watch.h"

#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/classes/project_settings.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/rect2i.hpp>

#include <cstdlib>
#include <cstring>

using namespace godot;

#define DESKTOP_WATCH_VERSION "1.0.0"

static bool per_monitor = false;

// True unless the project or the person running it asked to leave DPI awareness to Godot:
// the project setting "desktop_watch/per_monitor_dpi" = false, or DESKTOP_WATCH_DPI=system.
static bool want_per_monitor_dpi() {
	Engine *engine = Engine::get_singleton();
	if (engine && engine->is_editor_hint()) {
		return false; // never change the Godot editor itself
	}
	const char *env = std::getenv("DESKTOP_WATCH_DPI");
	if (env && std::strcmp(env, "system") == 0) {
		return false;
	}
	ProjectSettings *settings = ProjectSettings::get_singleton();
	if (settings && settings->has_setting("desktop_watch/per_monitor_dpi")) {
		return bool(settings->get_setting("desktop_watch/per_monitor_dpi"));
	}
	return true;
}

#ifdef _WIN32
// ============================================================================================
//  Windows
// ============================================================================================
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <shellapi.h>

#include <cwchar>

void desktop_watch_choose_dpi_awareness() {
	if (!want_per_monitor_dpi()) {
		return;
	}
	// Godot asks for "system" DPI awareness when it creates its display server. Asking for
	// per-monitor (v2) first means Windows tells Godot each screen's real scale and stops
	// stretching (blurring) windows on screens whose scale differs from the main one. Godot's
	// later request then fails harmlessly: awareness can only be chosen once. Windows 10 1703+.
	typedef BOOL(WINAPI * SetContext)(HANDLE);
	typedef HANDLE(WINAPI * GetContext)(void);
	typedef int(WINAPI * AwarenessOf)(HANDLE);
	HMODULE user32 = GetModuleHandleW(L"user32.dll");
	if (!user32) {
		return;
	}
	SetContext set_context = (SetContext)(void *)GetProcAddress(user32, "SetProcessDpiAwarenessContext");
	if (set_context && set_context((HANDLE)(INT_PTR)-4)) { // DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
		per_monitor = true;
		return;
	}
	// Already chosen (by a manifest, say): find out what it is.
	GetContext get_context = (GetContext)(void *)GetProcAddress(user32, "GetThreadDpiAwarenessContext");
	AwarenessOf awareness_of = (AwarenessOf)(void *)GetProcAddress(user32, "GetAwarenessFromDpiAwarenessContext");
	if (get_context && awareness_of) {
		per_monitor = awareness_of(get_context()) == 2; // DPI_AWARENESS_PER_MONITOR_AWARE
	}
}

static BOOL CALLBACK find_screens_origin(HMONITOR, HDC, LPRECT rect, LPARAM data) {
	POINT *origin = (POINT *)data;
	origin->x = rect->left < origin->x ? rect->left : origin->x;
	origin->y = rect->top < origin->y ? rect->top : origin->y;
	return TRUE;
}

// Godot counts screen positions from the top-left corner of all the screens together (never
// negative); Windows from the main screen's corner. This is the difference, worked out exactly
// as Godot does (DisplayServerWindows::_get_screens_origin).
static POINT screens_origin() {
	POINT origin = { 0, 0 };
	EnumDisplayMonitors(nullptr, nullptr, find_screens_origin, (LPARAM)&origin);
	return origin;
}

static Rect2i to_godot(const RECT &r, const POINT &origin) {
	return Rect2i(r.left - origin.x, r.top - origin.y, r.right - r.left, r.bottom - r.top);
}

static bool is_desktop_window(HWND window) {
	if (window == GetShellWindow() || window == GetDesktopWindow()) {
		return true;
	}
	wchar_t name[64] = { 0 };
	GetClassNameW(window, name, 63);
	// The desktop's icons live in Progman, or WorkerW behind a wallpaper: both cover the screen.
	return std::wcscmp(name, L"Progman") == 0 || std::wcscmp(name, L"WorkerW") == 0;
}

Dictionary DesktopWatch::foreground_window() {
	Dictionary info;
	info["ok"] = true;
	HWND window = GetForegroundWindow();
	info["window"] = window != nullptr;
	if (!window) {
		return info;
	}
	DWORD pid = 0;
	GetWindowThreadProcessId(window, &pid);
	const bool own = pid == GetCurrentProcessId();
	const bool desktop = is_desktop_window(window);
	RECT rect = { 0, 0, 0, 0 };
	GetWindowRect(window, &rect);
	MONITORINFO monitor = {};
	monitor.cbSize = sizeof(monitor);
	GetMonitorInfoW(MonitorFromWindow(window, MONITOR_DEFAULTTONEAREST), &monitor);
	const RECT &screen = monitor.rcMonitor;
	const bool covers = rect.left <= screen.left && rect.top <= screen.top && rect.right >= screen.right &&
			rect.bottom >= screen.bottom;
	// A maximised ordinary window can cover the screen too, when the taskbar hides itself; it
	// still has its title bar. A full-screen game or video has none.
	const LONG style = GetWindowLongW(window, GWL_STYLE);
	const bool has_title_bar = (style & WS_CAPTION) == WS_CAPTION;
	const bool maximised_window = IsZoomed(window) && has_title_bar;
	const POINT origin = screens_origin();
	info["own"] = own;
	info["desktop"] = desktop;
	info["fullscreen"] = !own && !desktop && covers && !maximised_window && IsWindowVisible(window) && !IsIconic(window);
	info["rect"] = to_godot(rect, origin);
	info["screen_rect"] = to_godot(screen, origin);
	return info;
}

int DesktopWatch::notification_state() {
	QUERY_USER_NOTIFICATION_STATE state;
	if (SHQueryUserNotificationState(&state) != S_OK) {
		return -1;
	}
	return int(state);
}

int DesktopWatch::power_source() {
	SYSTEM_POWER_STATUS status;
	if (!GetSystemPowerStatus(&status)) {
		return -1;
	}
	if (status.BatteryFlag == 128) {
		return 0; // no battery at all: a desktop computer
	}
	if (status.ACLineStatus == 0) {
		return 1;
	}
	return status.ACLineStatus == 1 ? 0 : -1;
}

double DesktopWatch::desktop_scale() {
	return 0.0; // Godot's screen_get_dpi() answers per screen
}

String DesktopWatch::backend() {
	return "win32";
}

#elif defined(__linux__) || defined(__FreeBSD__)
// ============================================================================================
//  Linux and FreeBSD, under X11 (also XWayland). Xlib is opened when first needed, so the
//  extension loads even where there is no X11 at all (it then answers "ok": false).
// ============================================================================================
#include <X11/Xatom.h>
#include <X11/Xlib.h>
#include <dlfcn.h>
#include <unistd.h>

void desktop_watch_choose_dpi_awareness() {
}

namespace {

struct Xlib {
	bool tried = false;
	void *handle = nullptr;
	Display *display = nullptr;
	Display *(*open_display)(const char *) = nullptr;
	Atom (*intern_atom)(Display *, const char *, Bool) = nullptr;
	int (*get_window_property)(Display *, ::Window, Atom, long, long, Bool, Atom, Atom *, int *, unsigned long *,
			unsigned long *, unsigned char **) = nullptr;
	int (*free)(void *) = nullptr;
	Status (*get_window_attributes)(Display *, ::Window, XWindowAttributes *) = nullptr;
	Bool (*translate_coordinates)(Display *, ::Window, ::Window, int, int, int *, int *, ::Window *) = nullptr;
	char *(*resource_manager_string)(Display *) = nullptr;
	int (*sync)(Display *, Bool) = nullptr;
	XErrorHandler (*set_error_handler)(XErrorHandler) = nullptr;
	::Window root = 0;
};

Xlib x;

// A window can close while it is being asked about. Xlib's usual answer to that is to end the
// program, so for the length of each question a handler that ignores errors is put in place,
// and Godot's own is put back afterwards (all on Godot's main thread, as Godot itself does).
int ignore_x_error(Display *, XErrorEvent *) {
	return 0;
}

template <typename T>
bool find(T &function, const char *name) {
	function = (T)dlsym(x.handle, name);
	return function != nullptr;
}

bool open_xlib() {
	if (x.tried) {
		return x.display != nullptr;
	}
	x.tried = true;
	x.handle = dlopen("libX11.so.6", RTLD_LAZY | RTLD_LOCAL);
	if (!x.handle) {
		return false;
	}
	bool ok = find(x.open_display, "XOpenDisplay") && find(x.intern_atom, "XInternAtom") &&
			find(x.get_window_property, "XGetWindowProperty") && find(x.free, "XFree") &&
			find(x.get_window_attributes, "XGetWindowAttributes") &&
			find(x.translate_coordinates, "XTranslateCoordinates") &&
			find(x.resource_manager_string, "XResourceManagerString") && find(x.sync, "XSync") &&
			find(x.set_error_handler, "XSetErrorHandler");
	if (!ok) {
		return false;
	}
	x.display = x.open_display(nullptr);
	if (!x.display) {
		return false;
	}
	x.root = DefaultRootWindow(x.display);
	return true;
}

// The 32-bit items of a property (windows, atoms, cardinals), or none.
bool read_items(::Window window, const char *property, Atom type, unsigned long *&items, unsigned long &count) {
	Atom actual_type;
	int format = 0;
	unsigned long after = 0;
	unsigned char *data = nullptr;
	count = 0;
	items = nullptr;
	int status = x.get_window_property(x.display, window, x.intern_atom(x.display, property, False), 0, 1024, False,
			type, &actual_type, &format, &count, &after, &data);
	if (status != Success || !data || format != 32 || count == 0) {
		if (data) {
			x.free(data);
		}
		count = 0;
		return false;
	}
	items = (unsigned long *)data; // Xlib hands 32-bit items back as longs
	return true;
}

bool has_atom(::Window window, const char *property, const char *wanted) {
	unsigned long *items = nullptr;
	unsigned long count = 0;
	if (!read_items(window, property, XA_ATOM, items, count)) {
		return false;
	}
	Atom atom = x.intern_atom(x.display, wanted, False);
	bool found = false;
	for (unsigned long i = 0; i < count; i++) {
		found = found || items[i] == atom;
	}
	x.free(items);
	return found;
}

} // namespace

Dictionary DesktopWatch::foreground_window() {
	Dictionary info;
	info["ok"] = false;
	if (!open_xlib()) {
		return info;
	}
	XErrorHandler previous = x.set_error_handler(ignore_x_error);
	unsigned long *items = nullptr;
	unsigned long count = 0;
	// Window managers that follow the standard (all the common ones) keep the window in front here.
	if (read_items(x.root, "_NET_ACTIVE_WINDOW", XA_WINDOW, items, count)) {
		::Window window = (::Window)items[0];
		x.free(items);
		info["ok"] = true;
		info["window"] = window != 0;
		if (window != 0) {
			bool own = false;
			if (read_items(window, "_NET_WM_PID", XA_CARDINAL, items, count)) {
				own = (pid_t)items[0] == getpid();
				x.free(items);
			}
			const bool desktop = has_atom(window, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DESKTOP");
			const bool fullscreen = has_atom(window, "_NET_WM_STATE", "_NET_WM_STATE_FULLSCREEN");
			XWindowAttributes attributes;
			int left = 0, top = 0;
			::Window child;
			Rect2i rect;
			if (x.get_window_attributes(x.display, window, &attributes) &&
					x.translate_coordinates(x.display, window, x.root, 0, 0, &left, &top, &child)) {
				rect = Rect2i(left, top, attributes.width, attributes.height);
			}
			info["own"] = own;
			info["desktop"] = desktop;
			info["fullscreen"] = fullscreen && !own && !desktop;
			info["rect"] = rect;
			info["screen_rect"] = rect; // a full-screen window is its screen
		}
	}
	x.sync(x.display, False);
	x.set_error_handler(previous);
	return info;
}

int DesktopWatch::notification_state() {
	return -1;
}

int DesktopWatch::power_source() {
	return -1;
}

double DesktopWatch::desktop_scale() {
	if (!open_xlib()) {
		return 0.0;
	}
	// GNOME, KDE and the rest tell X11 programs the interface scale as "Xft.dpi" (96 = 100%).
	const char *resources = x.resource_manager_string(x.display);
	if (!resources) {
		return 0.0;
	}
	const char *at = std::strstr(resources, "Xft.dpi:");
	if (!at) {
		return 0.0;
	}
	double dpi = std::atof(at + 8);
	return dpi >= 48.0 && dpi <= 960.0 ? dpi / 96.0 : 0.0;
}

String DesktopWatch::backend() {
	return open_xlib() ? "x11" : "none";
}

#else
// ============================================================================================
//  Anywhere else: nothing can be asked.
// ============================================================================================
void desktop_watch_choose_dpi_awareness() {
}

Dictionary DesktopWatch::foreground_window() {
	Dictionary info;
	info["ok"] = false;
	return info;
}

int DesktopWatch::notification_state() {
	return -1;
}

int DesktopWatch::power_source() {
	return -1;
}

double DesktopWatch::desktop_scale() {
	return 0.0;
}

String DesktopWatch::backend() {
	return "none";
}
#endif

bool DesktopWatch::per_monitor_dpi() {
	return per_monitor;
}

String DesktopWatch::version() {
	return DESKTOP_WATCH_VERSION;
}

void DesktopWatch::_bind_methods() {
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("foreground_window"), &DesktopWatch::foreground_window);
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("notification_state"), &DesktopWatch::notification_state);
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("power_source"), &DesktopWatch::power_source);
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("desktop_scale"), &DesktopWatch::desktop_scale);
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("per_monitor_dpi"), &DesktopWatch::per_monitor_dpi);
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("backend"), &DesktopWatch::backend);
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("version"), &DesktopWatch::version);
}
