@tool
extends EditorPlugin
## Hands the app's Android plugin library to Godot's Android export.
##
## The Kotlin code is in [code]android_plugin/[/code] (a Gradle project of its own, ignored by
## Godot). CI builds it before exporting and puts the [code].aar[/code] in
## [code]addons/pocket_buddies_android/bin/[/code]; this editor plugin then tells Godot's Android
## export about it, for the APK and the Google Play bundle alike.
##
## It is an editor plugin only: nothing of it is loaded when the app runs. In a build made
## without the library (a computer's checkout, before CI built it), the phone app still runs:
## app/android_background.gd finds no Android code and does nothing.

var _export: AndroidExport


func _enter_tree() -> void:
	_export = AndroidExport.new()
	add_export_plugin(_export)


func _exit_tree() -> void:
	if _export != null:
		remove_export_plugin(_export)
		_export = null


## The export plugin itself: it gives Godot the library for Android exports, if it is built.
class AndroidExport extends EditorExportPlugin:
	const LIBRARY := "pocket_buddies_android/bin/PocketBuddiesAndroid-release.aar"

	func _get_name() -> String:
		return "PocketBuddiesAndroid"

	# (Untyped, as Godot declares these two: a typed copy of a virtual can stop matching it.)
	func _supports_platform(platform) -> bool:
		return platform is EditorExportPlatformAndroid

	func _get_android_libraries(_platform, _debug) -> PackedStringArray:
		if not FileAccess.file_exists("res://addons/" + LIBRARY):
			# Not built yet (see addons/pocket_buddies_android/README.md): the app exports without it.
			push_warning("The Pocket Buddies Android library is not built, so the mate cannot float over other apps in this build.")
			return PackedStringArray()
		return PackedStringArray([LIBRARY])
