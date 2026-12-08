# Pocket Buddies Android

The Android plugin of the app: a mate that walks over the user's other apps, and the bubble it
holds up when a reminder rings.

- `plugin.cfg` and `export_plugin.gd`: the editor plugin that hands Godot's Android export the
  library.
- `bin/`: where the built library goes (`PocketBuddiesAndroid-release.aar`). It is not in the
  repository: CI builds it (see `android_plugin/README.md`).

In a build made without the library, the app runs as it always did: `app/android_background.gd`
finds no Android code and does nothing.
