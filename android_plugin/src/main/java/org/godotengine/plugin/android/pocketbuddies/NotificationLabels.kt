package org.godotengine.plugin.android.pocketbuddies

import android.content.Context
import org.json.JSONObject

/**
 * The words in the phone's notifications, which the GDScript side writes (see [Labels] in
 * app/labels.gd): the app has no English text of its own here, so every language is the same
 * code. They are kept in the phone's own storage too, so a reminder ringing after the app was
 * closed still has them.
 *
 * Keys: "stop", "dismiss", "snooze", "open", "floating_channel", "floating_channel_note",
 * "reminders_channel", "reminders_channel_note" and "floating" (with the mate's name in it).
 */
object NotificationLabels {
	private const val PREFS = "pocket_buddies_notifications"
	private const val KEY = "labels"

	private val values: MutableMap<String, String> = mutableMapOf()

	/** Takes the labels in [json] (a JSON object), and keeps them. */
	fun save(context: Context?, json: String) {
		val object_: JSONObject = try {
			JSONObject(json)
		} catch (problem: Exception) {
			JSONObject()
		}
		values.clear()
		for (key in object_.keys()) {
			values[key] = object_.optString(key)
		}
		context?.getSharedPreferences(PREFS, Context.MODE_PRIVATE)?.edit()?.putString(KEY, json)?.apply()
	}

	/** Reads back what was saved, if this process has not been given them yet. */
	fun load(context: Context) {
		if (!values.isEmpty()) {
			return
		}
		val json = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY, "") ?: return
		val object_: JSONObject = try {
			JSONObject(json)
		} catch (problem: Exception) {
			return
		}
		for (key in object_.keys()) {
			values[key] = object_.optString(key)
		}
	}

	/** The label for [key], or [fallback] when the app has not given one. */
	fun get(key: String, fallback: String): String = values[key] ?: fallback
}
