# Godot finds the methods a plugin shows to GDScript by looking, at runtime, for the ones
# marked @UsedByGodot (org.godotengine.godot.plugin.UsedByGodot). The app's Gradle build shrinks
# and obfuscates its code, which would take the annotation, and the methods' names, away: the
# singleton would then have no methods at all, and every call from GDScript would quietly do
# nothing. These rules travel inside the plugin's AAR and are applied to that build.
-keepattributes RuntimeVisibleAnnotations
-keep class org.godotengine.plugin.android.pocketbuddies.PocketBuddiesAndroidPlugin { *; }
-keepclassmembers class * {
    @org.godotengine.godot.plugin.UsedByGodot <methods>;
}
