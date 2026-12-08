// The Android plugin of the app: its Gradle settings.
//
// It is built on its own (CI does this before exporting), and its .aar is put in
// addons/pocket_buddies_android/bin/, where addons/pocket_buddies_android/export_plugin.gd
// hands it to Godot's Android export.

pluginManagement {
	repositories {
		google()
		mavenCentral()
		gradlePluginPortal()
	}
}

dependencyResolutionManagement {
	repositories {
		google()
		mavenCentral()
	}
}

rootProject.name = "PocketBuddiesAndroid"
