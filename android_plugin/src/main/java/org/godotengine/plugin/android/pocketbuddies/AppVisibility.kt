package org.godotengine.plugin.android.pocketbuddies

/**
 * Whether the Godot app itself is in front, as app/android_background.gd tells it
 * (`set_app_in_front`). A reminder ringing while the app is open is shown by the app's own note,
 * so the phone's notification is left out then. Set from the main thread, read from a receiver.
 */
object AppVisibility {
	@Volatile
	var inFront: Boolean = false
}
