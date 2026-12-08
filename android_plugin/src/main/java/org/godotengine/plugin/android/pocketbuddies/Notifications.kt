package org.godotengine.plugin.android.pocketbuddies

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.os.Build

/**
 * The phone's notification channel for the floating mate's own ongoing notification, made before
 * it is posted. (The reminders' notifications have theirs from the notification library that
 * puts them up: [code]native/phone_notify[/code].)
 *
 * Its name and description are [NotificationLabels]' (written in GDScript), so they are in the
 * user's language. A channel's name is only read the first time Android makes it: changing the
 * language later does not rename it, which is Android's way.
 */
object Notifications {
	const val CHANNEL_MATE = "pocket_buddies_mate"

	/** Makes the channel, where Android has channels (8 and later). */
	fun ensureChannels(context: Context) {
		if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) {
			return
		}
		NotificationLabels.load(context)
		val manager = context.getSystemService(NotificationManager::class.java) ?: return
		val mate = NotificationChannel(CHANNEL_MATE,
			NotificationLabels.get("floating_channel", "Floating mate"), NotificationManager.IMPORTANCE_LOW)
		mate.description = NotificationLabels.get("floating_channel_note", "")
		mate.setShowBadge(false)
		manager.createNotificationChannel(mate)
	}

	/** A notification builder for [channel], on every Android version. */
	fun builder(context: Context, channel: String): Notification.Builder {
		return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
			Notification.Builder(context, channel)
		} else {
			@Suppress("DEPRECATION")
			Notification.Builder(context)
		}
	}
}
