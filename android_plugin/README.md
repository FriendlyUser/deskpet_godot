# The Android plugin of the app

A mate that walks over the user's other apps. It is a small Android library (Kotlin) that Godot's
Android export takes in through `addons/pocket_buddies_android/`, and that
`app/android_background.gd` talks to from GDScript.

- `src/main/java/.../PocketBuddiesAndroidPlugin.kt`: the singleton GDScript calls
  (`Engine.get_singleton("PocketBuddiesAndroid")`): permissions, starting and stopping, leaving
  the app.
- `MateOverlayService.kt`: the foreground service and its floating window. It is not focusable
  and only as big as the mate, so every touch outside the mate goes to the app under it. Its
  notification has a Stop button.
- `MateOverlayView.kt`: the mate drawn in the window, from the PNGs Godot writes (or a simple mate
  of its own when a buddy is drawn in code), with its walking, hopping, dancing and dragging.
- `ReminderReceiver.kt`: a reminder that rang makes the floating mate hop and hold up the same
  words. The notification itself is put up by the app's notification library
  (`native/phone_notify`), which sends it; nothing here schedules an alarm.
- `Notifications.kt`, `NotificationLabels.kt`: the floating mate's notification channel, and the
  words in it (written by `Labels` in GDScript, in every language).

## Building it

Needs a JDK 17, the Android SDK, and Gradle (the project has a wrapper, `gradlew`). CI does
this before an Android export (`tools/android/build_plugin.sh`):

```bash
cd android_plugin
bash gradlew assembleRelease
cd ..
mkdir -p addons/pocket_buddies_android/bin
cp android_plugin/build/outputs/aar/*-release.aar addons/pocket_buddies_android/bin/PocketBuddiesAndroid-release.aar
```

The `build.gradle.kts` compiles against Godot's Android library from Maven Central
(`org.godotengine:godot`), for compiling only: the app's engine has it at run time. If that
version is gone, put any Godot 4.x `.aar` in a `libs/` folder and compile against that instead
(or give one with `-PgodotAar=/path/to/godot-lib.4.x.y.template_release.aar`).

The library is not in the repository: without it, the app still builds and runs, and the
floating mate is simply not there (`app/android_background.gd` finds no Android code and does
nothing).
