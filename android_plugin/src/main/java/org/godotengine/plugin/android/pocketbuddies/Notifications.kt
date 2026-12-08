package org.godotengine.plugin.android.pocketbuddies

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.os.Build

/**
 * The phone's notification channels, made before any notification is posted: one quiet one for
 * the floating mate's own ongoing notification, and a loud one for reminders.
 *
 * Their names and descriptions are [NotificationLabels]' (written in GDScript), so they are in
 * the user's language. A channel's name is only read the first time Android makes it: changing
 * the language later does not rename it, which is Android's way.
 */
object Notifications {
	const val CHANNEL_MATE = "pocket_buddies_mate"
	const val CHANNEL_REMINDERS = "pocket_buddies_reminders"

	/** Makes the two channels, where Android has channels (8 and later). */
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
		val reminders = NotificationChannel(CHANNEL_REMINDERS,
			NotificationLabels.get("reminders_channel", "Reminders"), NotificationManager.IMPORTANCE_HIGH)
		reminders.description = NotificationLabels.get("reminders_channel_note", "")
		manager.createNotificationChannel(reminders)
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
