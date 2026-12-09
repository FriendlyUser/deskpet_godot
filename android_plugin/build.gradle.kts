// The Android plugin of the app, as a library Godot's Android export takes in.
//
// What it adds: a mate floating over other apps (MateOverlayService), and the bubble it holds
// up when a reminder rings (ReminderReceiver). Its manifest declares the permissions and the
// components; its .aar is built here and handed to Godot by
// addons/pocket_buddies_android/export_plugin.gd.

plugins {
	id("com.android.library") version "8.5.2"
	id("org.jetbrains.kotlin.android") version "2.1.0"
}

android {
	namespace = "org.godotengine.plugin.android.pocketbuddies"
	compileSdk = 35

	defaultConfig {
		minSdk = 24
		// What the app's build must keep of this library: the methods GDScript calls by name,
		// found by their @UsedByGodot annotation at runtime (see consumer-rules.pro).
		consumerProguardFiles("consumer-rules.pro")
	}

	compileOptions {
		sourceCompatibility = JavaVersion.VERSION_17
		targetCompatibility = JavaVersion.VERSION_17
	}

	kotlinOptions {
		jvmTarget = "17"
	}
}

dependencies {
	// Godot's own Android classes (GodotPlugin and @UsedByGodot), for compiling only: at run
	// time the app's engine has them. Any 4.x release has the same few classes, and 4.2.0 is
	// the one on Maven Central that the Godot docs name.
	//
	// To check against the exact engine instead, give the release's own library:
	//   bash gradlew assembleRelease -PgodotAar=/path/to/godot-lib.4.x.y.template_release.aar
	// (it is on the engine's GitHub release page).
	val godotAar: String? = providers.gradleProperty("godotAar").orNull
	if (godotAar != null) {
		compileOnly(files(godotAar))
	} else {
		compileOnly("org.godotengine:godot:4.2.0.stable")
	}
}
