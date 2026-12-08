# phone_notify: a reminder's notification on Android

A phone does not run an app that is out of sight, so a reminder that comes due then cannot be
said by a mate. This little library lets the app leave its reminders with Android as it goes out
of sight: Android wakes the library at each reminder's time, the library puts up a notification,
and a tap on that opens the app, where a mate says the reminder. The app's side of it is
[app/phone_notifications.gd](../../app/phone_notifications.gd).

It is three small Java classes and no dependencies:

| Class | What it is |
| --- | --- |
| `Notify` | What the app calls, through Godot's `JavaClassWrapper`: `schedule`, `cancelAll`, `clearShown`, `allowed`, `waiting`, `ready`. Whole numbers and text only. |
| `NotifyReceiver` | What Android starts when an alarm goes off: it puts up the notification, and tells the app's Android plugin (`android_plugin/`), so the floating mate can hold up the same words. The app need not be running. |
| `NotifyStart` | Tells `Notify` which app it is part of, as the app's process starts. |

## What it asks of Android

- **No permission of its own.** The app's export preset asks for the leave to show notifications
  (`permissions/post_notifications` in `export_presets.cfg`), which Android 13 and later ask the
  user about.
- **Alarms of the ordinary kind** (`AlarmManager.setAndAllowWhileIdle`). They need no permission,
  and Android may deliver them a few minutes late, later on a phone that has lain idle. Exact
  alarms need a permission Google Play keeps for alarm clocks and calendars.
- **Nothing another app can reach**: the receiver and the provider are not exported.
- Alarms are forgotten when the phone is restarted. They are handed over again the next time
  the app goes out of sight.

## How it gets into the app

The library is packed as `addons/phone_notify.aar`. Godot's Gradle build takes every `.aar` that
lies directly in `addons/` into the app, with what its `AndroidManifest.xml` declares, so the
Android preset uses the Gradle build (`gradle_build/use_gradle_build=true`). A build without it
still works: the app finds no library, and says its reminders when it is next opened.

## Building it

```
bash native/phone_notify/build.sh            # writes addons/phone_notify.aar
bash native/phone_notify/build.sh --check    # is the one in addons/ what this source gives?
```

It needs a JDK and Android's `android.jar` (the newest platform under `$ANDROID_HOME`, or the jar
`$ANDROID_JAR` names). The `.aar` is committed, so exporting from the editor needs none of this;
the automatic builds run `--check` first. `--check` compares what is in the two libraries (each
file, and each class's fields and methods), not their bytes: two Java compilers may write the
same code a little differently.

## What has been tried

The everyday build tries it on an emulated phone (`.github/android/smoke.sh`): a timer is put in
the app's reminders, the app is sent to the background, the notification comes, and a tap brings
the app back with a mate holding up the reminder. It has not been tried on a real phone.
