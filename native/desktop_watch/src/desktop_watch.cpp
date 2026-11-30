// DesktopWatch: see desktop_watch.h for what it is and what it does (and does not) do.

#include "desktop_watch.h"

#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/classes/project_settings.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/rect2i.hpp>

#include <cstdlib>
#include <cstring>

using namespace godot;

#define DESKTOP_WATCH_VERSION "1.2.0"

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
#include <objbase.h>
#include <shobjidl.h>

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

// The taskbar's own list of buttons (ITaskbarList), for taking a window's button off it straight
// away. Made once, on Godot's main thread; COM stays set up on that thread for the life of the
// program. The GUIDs are written out here (they are fixed by Windows) so no uuid library is needed.
static ITaskbarList *taskbar_list() {
	static ITaskbarList *list = nullptr;
	static bool tried = false;
	if (tried) {
		return list;
	}
	tried = true;
	static const CLSID clsid_taskbar_list = { 0x56FDF344, 0xFD6D, 0x11d0, { 0x95, 0x8A, 0x00, 0x60, 0x97, 0xC9, 0xA0, 0x90 } };
	static const IID iid_taskbar_list = { 0x56FDF342, 0xFD6D, 0x11d0, { 0x95, 0x8A, 0x00, 0x60, 0x97, 0xC9, 0xA0, 0x90 } };
	// S_FALSE or RPC_E_CHANGED_MODE: COM is set up on this thread already, which is as good.
	CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);
	ITaskbarList *made = nullptr;
	if (SUCCEEDED(CoCreateInstance(clsid_taskbar_list, nullptr, CLSCTX_INPROC_SERVER, iid_taskbar_list, (void **)&made)) && made) {
		if (SUCCEEDED(made->HrInit())) {
			list = made;
		} else {
			made->Release();
		}
	}
	return list;
}

// A window of this program, or null.
static HWND own_window(int64_t handle) {
	HWND window = (HWND)(intptr_t)handle;
	if (!window || !IsWindow(window)) {
		return nullptr;
	}
	DWORD pid = 0;
	GetWindowThreadProcessId(window, &pid);
	return pid == GetCurrentProcessId() ? window : nullptr;
}

int DesktopWatch::in_taskbar(int64_t window) {
	HWND own = own_window(window);
	if (!own) {
		return -1;
	}
	const LONG_PTR style = GetWindowLongPtrW(own, GWL_EXSTYLE);
	return (style & WS_EX_TOOLWINDOW) && !(style & WS_EX_APPWINDOW) ? 0 : 1;
}

bool DesktopWatch::set_in_taskbar(int64_t window, bool shown) {
	HWND own = own_window(window);
	if (!own) {
		return false;
	}
	// The taskbar leaves out "tool windows", which also keeps them out of Alt+Tab. Godot sets the
	// styles again when it changes a window (always on top, minimised...), so the app asks again
	// after such changes; when the style is as wanted already, nothing is done.
	const LONG_PTR style = GetWindowLongPtrW(own, GWL_EXSTYLE);
	const LONG_PTR wanted = shown ? ((style & ~LONG_PTR(WS_EX_TOOLWINDOW)) | WS_EX_APPWINDOW)
								  : ((style | WS_EX_TOOLWINDOW) & ~LONG_PTR(WS_EX_APPWINDOW));
	if (wanted == style) {
		return true;
	}
	SetWindowLongPtrW(own, GWL_EXSTYLE, wanted);
	SetWindowPos(own, nullptr, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED);
	// The taskbar only looks at the style when a window is shown, so a window that is showing
	// already has its button taken off (or put back) by hand.
	if (IsWindowVisible(own)) {
		if (ITaskbarList *list = taskbar_list()) {
			if (shown) {
				list->AddTab(own);
			} else {
				list->DeleteTab(own);
			}
		}
	}
	return true;
}

double DesktopWatch::seconds_since_input() {
	LASTINPUTINFO info;
	info.cbSize = sizeof(info);
	info.dwTime = 0;
	if (!GetLastInputInfo(&info)) {
		return -1.0;
	}
	return double(DWORD(GetTickCount() - info.dwTime)) / 1000.0; // (DWORD arithmetic: fine across the 49-day wrap)
}

// ---- Other programs' windows, for the mates to perch on ------------------------------------

// DwmGetWindowAttribute, looked up in dwmapi.dll the first time it is needed (it is there on every
// Windows the app runs on), so the library needs no import library for it. Godot has loaded
// dwmapi.dll already; if not, it is loaded from Windows' own folder (System32) and nowhere else, so
// a dwmapi.dll lying next to the program or in the current folder is never picked up.
typedef HRESULT(WINAPI *DwmGetWindowAttributeFunction)(HWND, DWORD, PVOID, DWORD);

#ifndef LOAD_LIBRARY_SEARCH_SYSTEM32
#define LOAD_LIBRARY_SEARCH_SYSTEM32 0x00000800
#endif

static DwmGetWindowAttributeFunction dwm_get_window_attribute() {
	static DwmGetWindowAttributeFunction function = nullptr;
	static bool tried = false;
	if (!tried) {
		tried = true;
		HMODULE dwm = GetModuleHandleW(L"dwmapi.dll");
		if (!dwm) {
			dwm = LoadLibraryExW(L"dwmapi.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
		}
		if (dwm) {
			function = (DwmGetWindowAttributeFunction)(void *)GetProcAddress(dwm, "DwmGetWindowAttribute");
		}
	}
	return function;
}

// A window's outline as a person sees it: without the invisible borders Windows 10 and 11 keep
// round a window for resizing it (DWMWA_EXTENDED_FRAME_BOUNDS), so its top is its title bar's.
// Those bounds are always in the screen's real pixels, which are Godot's too only when this program
// is per-monitor DPI aware. Otherwise Windows scales the positions it gives the program, Godot's and
// GetWindowRect's alike, and GetWindowRect (invisible borders and all) is the one that matches.
static RECT seen_rect(HWND window) {
	RECT rect = { 0, 0, 0, 0 };
	DwmGetWindowAttributeFunction get = per_monitor ? dwm_get_window_attribute() : nullptr;
	if (!get || get(window, 9 /* DWMWA_EXTENDED_FRAME_BOUNDS */, &rect, sizeof(rect)) != S_OK) {
		GetWindowRect(window, &rect);
	}
	return rect;
}

// True for a window a person can see on the desktop now: shown, not minimised, not hidden by
// Windows because it is on another virtual desktop (cloaked), not a tool window (palettes, the
// taskbar's helpers), not an overlay that lets every click through, and neither the desktop itself
// nor the taskbar.
static bool seen_window(HWND window) {
	if (!IsWindowVisible(window) || IsIconic(window) || is_desktop_window(window)) {
		return false;
	}
	const LONG_PTR ex_style = GetWindowLongPtrW(window, GWL_EXSTYLE);
	if ((ex_style & WS_EX_TOOLWINDOW) && !(ex_style & WS_EX_APPWINDOW)) {
		return false;
	}
	// Layered and transparent to the mouse: a click-through overlay (a game's frame counter, a
	// screen dimmer, a recording frame), drawn over other windows but nothing to stand on.
	if ((ex_style & WS_EX_LAYERED) && (ex_style & WS_EX_TRANSPARENT)) {
		return false;
	}
	DWORD cloaked = 0;
	DwmGetWindowAttributeFunction get = dwm_get_window_attribute();
	if (get && get(window, 14 /* DWMWA_CLOAKED */, &cloaked, sizeof(cloaked)) == S_OK && cloaked) {
		return false;
	}
	wchar_t name[64] = { 0 };
	GetClassNameW(window, name, 63);
	if (std::wcscmp(name, L"Shell_TrayWnd") == 0 || std::wcscmp(name, L"Shell_SecondaryTrayWnd") == 0) {
		return false;
	}
	const RECT rect = seen_rect(window);
	return rect.right > rect.left && rect.bottom > rect.top;
}

struct SeenWindows {
	Array *list;
	POINT origin;
};

static BOOL CALLBACK add_seen_window(HWND window, LPARAM data) {
	SeenWindows *seen = (SeenWindows *)data;
	if (seen_window(window)) {
		DWORD pid = 0;
		GetWindowThreadProcessId(window, &pid);
		Dictionary info;
		info["id"] = (int64_t)(intptr_t)window;
		info["rect"] = to_godot(seen_rect(window), seen->origin);
		info["own"] = pid == GetCurrentProcessId();
		info["maximised"] = IsZoomed(window) != FALSE;
		seen->list->push_back(info);
	}
	return TRUE;
}

Array DesktopWatch::windows() {
	Array list;
	SeenWindows seen = { &list, screens_origin() };
	EnumWindows(add_seen_window, (LPARAM)&seen); // front first, as Windows keeps them
	return list;
}

Dictionary DesktopWatch::window_rect(int64_t id) {
	Dictionary info;
	info["ok"] = true;
	HWND window = (HWND)(intptr_t)id;
	const bool there = window && IsWindow(window);
	info["shown"] = there && seen_window(window);
	if (there) {
		info["rect"] = to_godot(seen_rect(window), screens_origin());
	}
	return info;
}

#elif defined(__linux__) || defined(__FreeBSD__)
// ============================================================================================
//  Linux and FreeBSD, under X11 (also XWayland). Xlib is opened when first needed, so the
//  extension loads even where there is no X11 at all (it then answers "ok": false).
//
//  Each question to the X server is a round trip to it, tens of microseconds, so they are kept
//  few: the property names are looked up once, each window's attributes and _NET_WM_STATE are
//  asked once per call, and what never changes in a window's life is kept between calls.
// ============================================================================================
#include <X11/Xatom.h>
#include <X11/Xlib.h>
#include <dlfcn.h>
#include <unistd.h>

#include <unordered_map>
#include <vector>

void desktop_watch_choose_dpi_awareness() {
}

namespace {

struct Xlib {
	bool tried = false;
	void *handle = nullptr;
	Display *display = nullptr;
	Display *(*open_display)(const char *) = nullptr;
	Status (*intern_atoms)(Display *, char **, int, Bool, Atom *) = nullptr;
	int (*get_window_property)(Display *, ::Window, Atom, long, long, Bool, Atom, Atom *, int *, unsigned long *,
			unsigned long *, unsigned char **) = nullptr;
	int (*free)(void *) = nullptr;
	Status (*get_window_attributes)(Display *, ::Window, XWindowAttributes *) = nullptr;
	Bool (*translate_coordinates)(Display *, ::Window, ::Window, int, int, int *, int *, ::Window *) = nullptr;
	char *(*resource_manager_string)(Display *) = nullptr;
	int (*sync)(Display *, Bool) = nullptr;
	XErrorHandler (*set_error_handler)(XErrorHandler) = nullptr;
	// For the taskbar (optional: without them, only the taskbar is left alone).
	Status (*send_event)(Display *, ::Window, Bool, long, XEvent *) = nullptr;
	int (*change_property)(Display *, ::Window, Atom, Atom, int, int, const unsigned char *, int) = nullptr;
	::Window root = 0;
};

Xlib x;

// The names (atoms) of the properties asked about, and of their values: looked up once, when Xlib
// is opened, in one round trip for them all.
struct Atoms {
	Atom active_window = None;
	Atom client_list_stacking = None;
	Atom current_desktop = None;
	Atom supporting_wm_check = None;
	Atom wm_desktop = None;
	Atom wm_pid = None;
	Atom wm_window_type = None;
	Atom type_normal = None;
	Atom type_dialog = None;
	Atom type_desktop = None;
	Atom wm_state = None;
	Atom state_hidden = None;
	Atom state_fullscreen = None;
	Atom state_maximized_vert = None;
	Atom state_maximized_horz = None;
	Atom state_skip_taskbar = None;
	Atom state_skip_pager = None;
	Atom frame_extents = None;
	Atom gtk_frame_extents = None;
};

Atoms atoms;

void find_atoms() {
	struct Named {
		Atom *atom;
		const char *name;
	};
	const Named named[] = {
		{ &atoms.active_window, "_NET_ACTIVE_WINDOW" },
		{ &atoms.client_list_stacking, "_NET_CLIENT_LIST_STACKING" },
		{ &atoms.current_desktop, "_NET_CURRENT_DESKTOP" },
		{ &atoms.supporting_wm_check, "_NET_SUPPORTING_WM_CHECK" },
		{ &atoms.wm_desktop, "_NET_WM_DESKTOP" },
		{ &atoms.wm_pid, "_NET_WM_PID" },
		{ &atoms.wm_window_type, "_NET_WM_WINDOW_TYPE" },
		{ &atoms.type_normal, "_NET_WM_WINDOW_TYPE_NORMAL" },
		{ &atoms.type_dialog, "_NET_WM_WINDOW_TYPE_DIALOG" },
		{ &atoms.type_desktop, "_NET_WM_WINDOW_TYPE_DESKTOP" },
		{ &atoms.wm_state, "_NET_WM_STATE" },
		{ &atoms.state_hidden, "_NET_WM_STATE_HIDDEN" },
		{ &atoms.state_fullscreen, "_NET_WM_STATE_FULLSCREEN" },
		{ &atoms.state_maximized_vert, "_NET_WM_STATE_MAXIMIZED_VERT" },
		{ &atoms.state_maximized_horz, "_NET_WM_STATE_MAXIMIZED_HORZ" },
		{ &atoms.state_skip_taskbar, "_NET_WM_STATE_SKIP_TASKBAR" },
		{ &atoms.state_skip_pager, "_NET_WM_STATE_SKIP_PAGER" },
		{ &atoms.frame_extents, "_NET_FRAME_EXTENTS" },
		{ &atoms.gtk_frame_extents, "_GTK_FRAME_EXTENTS" },
	};
	const int count = sizeof(named) / sizeof(named[0]);
	char *names[count];
	Atom found[count];
	for (int i = 0; i < count; i++) {
		names[i] = (char *)named[i].name;
		found[i] = None;
	}
	x.intern_atoms(x.display, names, count, False, found);
	for (int i = 0; i < count; i++) {
		*named[i].atom = found[i];
	}
}

// The X11 screen saver extension (libXss), which knows how long since the keyboard or mouse was
// last used. Its one structure is written out here, so its headers are not needed to build.
struct ScreenSaverInfo {
	::Window window;
	int state;
	int kind;
	unsigned long til_or_since;
	unsigned long idle; // milliseconds
	unsigned long event_mask;
};

struct Xss {
	bool tried = false;
	void *handle = nullptr;
	Bool (*query_extension)(Display *, int *, int *) = nullptr;
	ScreenSaverInfo *(*alloc_info)() = nullptr;
	Status (*query_info)(Display *, Drawable, ScreenSaverInfo *) = nullptr;
	ScreenSaverInfo *info = nullptr;
};

Xss xss;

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
	bool ok = find(x.open_display, "XOpenDisplay") && find(x.intern_atoms, "XInternAtoms") &&
			find(x.get_window_property, "XGetWindowProperty") && find(x.free, "XFree") &&
			find(x.get_window_attributes, "XGetWindowAttributes") &&
			find(x.translate_coordinates, "XTranslateCoordinates") &&
			find(x.resource_manager_string, "XResourceManagerString") && find(x.sync, "XSync") &&
			find(x.set_error_handler, "XSetErrorHandler");
	if (!ok) {
		return false;
	}
	find(x.send_event, "XSendEvent");
	find(x.change_property, "XChangeProperty");
	x.display = x.open_display(nullptr);
	if (!x.display) {
		return false;
	}
	x.root = DefaultRootWindow(x.display);
	XErrorHandler previous = x.set_error_handler(ignore_x_error);
	find_atoms();
	x.sync(x.display, False);
	x.set_error_handler(previous);
	return true;
}

// All the 32-bit items of a property (windows, atoms, cardinals; up to 1024), or none. The caller
// frees them (x.free). Xlib hands such items back as longs, and on a 64-bit system sign-extends
// them: a CARDINAL of 0xFFFFFFFF ("on all desktops") would come back as 0xFFFFFFFFFFFFFFFF. So
// each is cut back to its 32 bits here (and in read_values).
bool read_items(::Window window, Atom property, Atom type, unsigned long *&items, unsigned long &count) {
	Atom actual_type;
	int format = 0;
	unsigned long after = 0;
	unsigned char *data = nullptr;
	count = 0;
	items = nullptr;
	int status = x.get_window_property(x.display, window, property, 0, 1024, False, type, &actual_type, &format,
			&count, &after, &data);
	if (status != Success || !data || format != 32 || count == 0) {
		if (data) {
			x.free(data);
		}
		count = 0;
		return false;
	}
	items = (unsigned long *)data;
	for (unsigned long i = 0; i < count; i++) {
		items[i] &= 0xFFFFFFFFul;
	}
	return true;
}

// The first "most" 32-bit items of a property, copied into "values": how many there were (0 for
// none, or a window that has gone).
unsigned long read_values(::Window window, Atom property, Atom type, unsigned long *values, unsigned long most) {
	Atom actual_type;
	int format = 0;
	unsigned long count = 0;
	unsigned long after = 0;
	unsigned char *data = nullptr;
	if (x.get_window_property(x.display, window, property, 0, (long)most, False, type, &actual_type, &format,
				&count, &after, &data) != Success ||
			!data || format != 32) {
		count = 0;
	}
	const unsigned long *items = (const unsigned long *)data;
	count = count < most ? count : most;
	for (unsigned long i = 0; i < count; i++) {
		values[i] = items[i] & 0xFFFFFFFFul;
	}
	if (data) {
		x.free(data);
	}
	return count;
}

// The atoms of a list property (a window's _NET_WM_STATE or _NET_WM_WINDOW_TYPE), read once to
// be looked through as often as needed. (A window has a handful; the first 32 are kept.)
struct AtomList {
	unsigned long items[32];
	unsigned long count = 0;

	AtomList(::Window window, Atom property) {
		count = read_values(window, property, XA_ATOM, items, 32);
	}

	bool has(Atom atom) const {
		for (unsigned long i = 0; i < count; i++) {
			if (items[i] == atom) {
				return true;
			}
		}
		return false;
	}
};

} // namespace

Dictionary DesktopWatch::foreground_window() {
	Dictionary info;
	info["ok"] = false;
	if (!open_xlib()) {
		return info;
	}
	XErrorHandler previous = x.set_error_handler(ignore_x_error);
	unsigned long window = 0;
	// Window managers that follow the standard (all the common ones) keep the window in front here.
	const bool told = read_values(x.root, atoms.active_window, XA_WINDOW, &window, 1) == 1;
	bool own = false, desktop = false, fullscreen = false;
	Rect2i rect;
	if (told && window != 0) {
		unsigned long pid = 0;
		own = read_values(window, atoms.wm_pid, XA_CARDINAL, &pid, 1) == 1 && pid == (unsigned long)getpid();
		desktop = AtomList(window, atoms.wm_window_type).has(atoms.type_desktop);
		fullscreen = AtomList(window, atoms.wm_state).has(atoms.state_fullscreen);
		XWindowAttributes attributes;
		int left = 0, top = 0;
		::Window child;
		if (x.get_window_attributes(x.display, window, &attributes) &&
				x.translate_coordinates(x.display, window, x.root, 0, 0, &left, &top, &child)) {
			rect = Rect2i(left, top, attributes.width, attributes.height);
		}
	}
	x.sync(x.display, False);
	x.set_error_handler(previous);
	if (told) {
		info["ok"] = true;
		info["window"] = window != 0;
		if (window != 0) {
			info["own"] = own;
			info["desktop"] = desktop;
			info["fullscreen"] = fullscreen && !own && !desktop;
			info["rect"] = rect;
			info["screen_rect"] = rect; // a full-screen window is its screen
		}
	}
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

namespace {

// True when a window manager that follows the standard is running (it says so on the root window).
bool window_manager_running() {
	unsigned long check = 0;
	return read_values(x.root, atoms.supporting_wm_check, XA_WINDOW, &check, 1) == 1;
}

} // namespace

int DesktopWatch::in_taskbar(int64_t window) {
	if (!open_xlib() || window == 0) {
		return -1;
	}
	XErrorHandler previous = x.set_error_handler(ignore_x_error);
	XWindowAttributes attributes;
	int answer = -1;
	if (x.get_window_attributes(x.display, (::Window)window, &attributes)) {
		// A window the window manager does not look after (override-redirect: Godot makes its
		// windows that take no focus so) never has a taskbar button.
		answer = attributes.override_redirect ||
						AtomList((::Window)window, atoms.wm_state).has(atoms.state_skip_taskbar)
				? 0
				: 1;
	}
	x.sync(x.display, False);
	x.set_error_handler(previous);
	return answer;
}

bool DesktopWatch::set_in_taskbar(int64_t window, bool shown) {
	if (!open_xlib() || window == 0 || !x.send_event || !x.change_property) {
		return false;
	}
	const int now = in_taskbar(window);
	if (now < 0) {
		return false; // no such window
	}
	if (now == (shown ? 1 : 0)) {
		return true; // as wanted already
	}
	XErrorHandler previous = x.set_error_handler(ignore_x_error);
	const ::Window target = (::Window)window;
	XWindowAttributes attributes;
	if (!x.get_window_attributes(x.display, target, &attributes) || attributes.override_redirect) {
		// Gone, or a window no window manager looks after: it has no button to put back.
		x.set_error_handler(previous);
		return false;
	}
	const bool showing = attributes.map_state != IsUnmapped;
	if (showing && window_manager_running()) {
		// The standard way for a window that is showing: ask the window manager, which keeps the
		// window's state (and the taskbar, and the pager, follow it).
		XEvent event;
		std::memset(&event, 0, sizeof(event));
		event.xclient.type = ClientMessage;
		event.xclient.window = target;
		event.xclient.message_type = atoms.wm_state;
		event.xclient.format = 32;
		event.xclient.data.l[0] = shown ? 0 : 1; // _NET_WM_STATE_REMOVE, _NET_WM_STATE_ADD
		event.xclient.data.l[1] = (long)atoms.state_skip_taskbar;
		event.xclient.data.l[2] = (long)atoms.state_skip_pager;
		event.xclient.data.l[3] = 1; // asked for by an ordinary program
		x.send_event(x.display, x.root, False, SubstructureRedirectMask | SubstructureNotifyMask, &event);
	} else {
		// Not showing, or no window manager to ask: the property is the window's own to set.
		unsigned long *items = nullptr;
		unsigned long count = 0;
		read_items(target, atoms.wm_state, XA_ATOM, items, count);
		long kept[64];
		int n = 0;
		for (unsigned long i = 0; i < count && n < 62; i++) {
			if (items[i] != atoms.state_skip_taskbar && items[i] != atoms.state_skip_pager) {
				kept[n++] = (long)items[i];
			}
		}
		if (items) {
			x.free(items);
		}
		if (!shown) {
			kept[n++] = (long)atoms.state_skip_taskbar;
			kept[n++] = (long)atoms.state_skip_pager;
		}
		x.change_property(x.display, target, atoms.wm_state, XA_ATOM, 32, PropModeReplace, (const unsigned char *)kept,
				n);
	}
	x.sync(x.display, False);
	x.set_error_handler(previous);
	return true;
}

double DesktopWatch::seconds_since_input() {
	if (!open_xlib()) {
		return -1.0;
	}
	if (!xss.tried) {
		xss.tried = true;
		xss.handle = dlopen("libXss.so.1", RTLD_LAZY | RTLD_LOCAL);
		if (xss.handle) {
			xss.query_extension = (Bool(*)(Display *, int *, int *))dlsym(xss.handle, "XScreenSaverQueryExtension");
			xss.alloc_info = (ScreenSaverInfo * (*)()) dlsym(xss.handle, "XScreenSaverAllocInfo");
			xss.query_info = (Status(*)(Display *, Drawable, ScreenSaverInfo *))dlsym(xss.handle, "XScreenSaverQueryInfo");
			int event_base = 0, error_base = 0;
			if (xss.query_extension && xss.alloc_info && xss.query_info &&
					xss.query_extension(x.display, &event_base, &error_base)) {
				xss.info = xss.alloc_info();
			}
		}
	}
	if (!xss.info) {
		return -1.0;
	}
	XErrorHandler previous = x.set_error_handler(ignore_x_error);
	const Status ok = xss.query_info(x.display, x.root, xss.info);
	x.set_error_handler(previous);
	return ok ? double(xss.info->idle) / 1000.0 : -1.0;
}

namespace {

// What never changes in a window's life, kept from one call of windows() to the next so that it is
// asked once: whether it is an ordinary window or a dialog (_NET_WM_WINDOW_TYPE; not a dock or
// panel, the desktop, a menu, a tooltip or a notification), and whether it is this program's
// (_NET_WM_PID). Only the windows in the window manager's latest list are kept.
struct Known {
	signed char ordinary = -1; // -1: not asked yet
	signed char own = -1;
};

std::unordered_map<::Window, Known> known;

// A window a person can see, as windows() found it.
struct SeenWindow {
	::Window id = 0;
	Rect2i rect;
	bool own = false;
	bool maximised = false;
};

// The desktop (workspace) shown now, or -1 where the window manager does not say.
long current_desktop() {
	unsigned long desktop = 0;
	return read_values(x.root, atoms.current_desktop, XA_CARDINAL, &desktop, 1) == 1 ? (long)desktop : -1;
}

// A window's outline on the screen, from its attributes: its frame and title bar, which the window
// manager draws (_NET_FRAME_EXTENTS), included. A window without a frame may draw its own title bar
// (GTK's client-side decorations, most GNOME programs), with an invisible margin round it for its
// shadow (_GTK_FRAME_EXTENTS), which is left out. False if it cannot be asked (it has gone).
bool seen_rect(::Window window, const XWindowAttributes &attributes, Rect2i &rect) {
	int left = 0, top = 0;
	::Window child;
	if (!x.translate_coordinates(x.display, window, x.root, 0, 0, &left, &top, &child)) {
		return false;
	}
	// Left, right, top and bottom: added round the window for a frame, taken off it for a shadow.
	unsigned long extents[4] = { 0, 0, 0, 0 };
	long grow[4] = { 0, 0, 0, 0 };
	if (read_values(window, atoms.frame_extents, XA_CARDINAL, extents, 4) == 4) {
		for (int i = 0; i < 4; i++) {
			grow[i] = (long)extents[i];
		}
	}
	if (grow[0] == 0 && grow[1] == 0 && grow[2] == 0 && grow[3] == 0 &&
			read_values(window, atoms.gtk_frame_extents, XA_CARDINAL, extents, 4) == 4) {
		for (int i = 0; i < 4; i++) {
			grow[i] = -(long)extents[i];
		}
	}
	rect = Rect2i(left - grow[0], top - grow[2], attributes.width + grow[0] + grow[1],
			attributes.height + grow[2] + grow[3]);
	return rect.size.x > 0 && rect.size.y > 0;
}

// True for a window a person can see now (described into "seen"): showing, an ordinary window or a
// dialog, not minimised (_NET_WM_STATE_HIDDEN), and on the desktop shown now or on all of them.
// "what" is what earlier calls found out about it, and is added to. The questions that can leave a
// window out most cheaply come first: a dock, a panel or the desktop is known from earlier calls
// (nothing to ask), and a window that is not showing (minimised, or on another desktop, with most
// window managers) is left out on its attributes, the first round trip.
bool seen_window(::Window window, long desktop, Known &what, SeenWindow &seen) {
	if (what.ordinary == 0) {
		return false;
	}
	XWindowAttributes attributes;
	if (!x.get_window_attributes(x.display, window, &attributes) || attributes.map_state != IsViewable) {
		return false;
	}
	if (what.ordinary < 0) {
		const AtomList type(window, atoms.wm_window_type);
		// (A window with no type is an ordinary one, by the standard.)
		what.ordinary = type.count == 0 || type.has(atoms.type_normal) || type.has(atoms.type_dialog);
		if (!what.ordinary) {
			return false;
		}
	}
	const AtomList state(window, atoms.wm_state);
	if (state.has(atoms.state_hidden)) {
		return false;
	}
	unsigned long on = 0;
	if (desktop >= 0 && read_values(window, atoms.wm_desktop, XA_CARDINAL, &on, 1) == 1 && on != 0xFFFFFFFFul &&
			on != (unsigned long)desktop) {
		return false; // on another desktop (0xFFFFFFFF: on all of them)
	}
	if (!seen_rect(window, attributes, seen.rect)) {
		return false;
	}
	if (what.own < 0) {
		unsigned long pid = 0;
		what.own = read_values(window, atoms.wm_pid, XA_CARDINAL, &pid, 1) == 1 && pid == (unsigned long)getpid();
	}
	seen.id = window;
	seen.own = what.own == 1;
	seen.maximised = state.has(atoms.state_maximized_vert) && state.has(atoms.state_maximized_horz);
	return true;
}

// Every window a person can see now, the one in front first.
void find_seen_windows(std::vector<SeenWindow> &list) {
	std::unordered_map<::Window, Known> still;
	unsigned long *items = nullptr;
	unsigned long count = 0;
	// Window managers that follow the standard keep their windows here, the one at the back first.
	if (read_items(x.root, atoms.client_list_stacking, XA_WINDOW, items, count)) {
		const long desktop = current_desktop();
		for (unsigned long i = count; i-- > 0;) {
			const ::Window window = (::Window)items[i];
			const auto found = known.find(window);
			Known what = found != known.end() ? found->second : Known();
			SeenWindow seen;
			if (seen_window(window, desktop, what, seen)) {
				list.push_back(seen);
			}
			still[window] = what;
		}
		x.free(items);
	}
	known.swap(still);
}

} // namespace

Array DesktopWatch::windows() {
	Array list;
	if (!open_xlib()) {
		return list;
	}
	std::vector<SeenWindow> seen;
	XErrorHandler previous = x.set_error_handler(ignore_x_error);
	find_seen_windows(seen);
	x.sync(x.display, False);
	x.set_error_handler(previous);
	for (const SeenWindow &window : seen) {
		Dictionary info;
		info["id"] = (int64_t)window.id;
		info["rect"] = window.rect;
		info["own"] = window.own;
		info["maximised"] = window.maximised;
		list.push_back(info);
	}
	return list;
}

Dictionary DesktopWatch::window_rect(int64_t id) {
	Dictionary info;
	info["ok"] = false;
	if (!open_xlib()) {
		return info;
	}
	const ::Window window = (::Window)id;
	XErrorHandler previous = x.set_error_handler(ignore_x_error);
	XWindowAttributes attributes;
	Rect2i rect;
	const bool there = id != 0 && x.get_window_attributes(x.display, window, &attributes) &&
			seen_rect(window, attributes, rect);
	// Still showing, and not minimised. (A window on another desktop is taken off the screen by the
	// window manager, which its attributes show; its type and its desktop are for windows() to ask.)
	const bool shown = there && attributes.map_state == IsViewable &&
			!AtomList(window, atoms.wm_state).has(atoms.state_hidden);
	x.sync(x.display, False);
	x.set_error_handler(previous);
	info["ok"] = true;
	info["shown"] = shown;
	if (there) {
		info["rect"] = rect;
	}
	return info;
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

int DesktopWatch::in_taskbar(int64_t) {
	return -1;
}

bool DesktopWatch::set_in_taskbar(int64_t, bool) {
	return false;
}

double DesktopWatch::seconds_since_input() {
	return -1.0;
}

Array DesktopWatch::windows() {
	return Array();
}

Dictionary DesktopWatch::window_rect(int64_t) {
	Dictionary info;
	info["ok"] = false;
	return info;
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
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("in_taskbar", "window"), &DesktopWatch::in_taskbar);
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("set_in_taskbar", "window", "shown"), &DesktopWatch::set_in_taskbar);
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("seconds_since_input"), &DesktopWatch::seconds_since_input);
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("windows"), &DesktopWatch::windows);
	ClassDB::bind_static_method("DesktopWatch", D_METHOD("window_rect", "id"), &DesktopWatch::window_rect);
}
