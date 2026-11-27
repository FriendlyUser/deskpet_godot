// Registers DesktopWatch with Godot, and (on Windows) chooses per-monitor DPI awareness early.

#include <gdextension_interface.h>

#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/core/defs.hpp>
#include <godot_cpp/godot.hpp>

#include "desktop_watch.h"

using namespace godot;

static void initialize_desktop_watch(ModuleInitializationLevel p_level) {
	// SERVERS comes before Godot creates its display server (main.cpp: the extensions' SERVERS
	// level is initialised before DisplayServer::create), which is the last moment the process's
	// DPI awareness can be chosen.
	if (p_level == MODULE_INITIALIZATION_LEVEL_SERVERS) {
		desktop_watch_choose_dpi_awareness();
	}
	if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {
		GDREGISTER_CLASS(DesktopWatch);
	}
}

static void uninitialize_desktop_watch(ModuleInitializationLevel p_level) {
}

extern "C" {
GDExtensionBool GDE_EXPORT desktop_watch_library_init(GDExtensionInterfaceGetProcAddress p_get_proc_address,
		GDExtensionClassLibraryPtr p_library, GDExtensionInitialization *r_initialization) {
	GDExtensionBinding::InitObject init_obj(p_get_proc_address, p_library, r_initialization);
	init_obj.register_initializer(initialize_desktop_watch);
	init_obj.register_terminator(uninitialize_desktop_watch);
	init_obj.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SERVERS);
	return init_obj.init();
}
}
