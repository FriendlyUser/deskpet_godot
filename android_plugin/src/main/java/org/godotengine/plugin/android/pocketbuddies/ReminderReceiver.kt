package org.godotengine.plugin.android.pocketbuddies

import android.app.Notification
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.graphics.drawable.Icon

/**
 * A reminder ringing, from an alarm of [ReminderScheduler]: the phone shows a notification
 * (unless the app itself is in front, where its own note says it), and the floating mate, if it
 * is running, hops and holds up the same words.
 *
 * The notification's two buttons come back here too: [ACTION_SNOOZE] rings again in ten
 * minutes, [ACTION_DISMISS] only takes the notification away.
 */
class ReminderReceiver : BroadcastReceiver() {

	companion object {
		const val ACTION_RING = "org.godotengine.plugin.android.pocketbuddies.RING"
		const val ACTION_SNOOZE = "org.godotengine.plugin.android.pocketbuddies.SNOOZE"
		const val ACTION_DISMISS = "org.godotengine.plugin.android.pocketbuddies.DISMISS"
		const val EXTRA_ID = "id"
		const val EXTRA_TITLE = "title"
		const val EXTRA_BODY = "body"
		/** How long Snooze waits, in milliseconds. */
		const val SNOOZE_MS = 10 * 60 * 1000L
	}

	override fun onReceive(context: Context, intent: Intent) {
		val id = intent.getStringExtra(EXTRA_ID) ?: return
		when (intent.action) {
			ACTION_RING -> ring(context, id, intent.getStringExtra(EXTRA_TITLE) ?: "", intent.getStringExtra(EXTRA_BODY) ?: "")
			ACTION_SNOOZE -> snooze(context, id, intent.getStringExtra(EXTRA_TITLE) ?: "", intent.getStringExtra(EXTRA_BODY) ?: "")
			ACTION_DISMISS -> dismiss(context, id)
		}
	}

	private fun ring(context: Context, id: String, title: String, body: String) {
		MateOverlayService.showReminder(title, body)
		ReminderScheduler.forget(context, id)
		// The app in front shows its own note for the same reminder: the phone's would be a second.
		if (AppVisibility.inFront) {
			return
		}
		NotificationLabels.load(context)
		Notifications.ensureChannels(context)
		val manager = context.getSystemService(NotificationManager::class.java) ?: return
		val open = PendingIntent.getActivity(context, 0,
			context.packageManager.getLaunchIntentForPackage(context.packageName),
			PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
		val icon = Icon.createWithResource(context, R.drawable.ic_mate)
		val builder = Notifications.builder(context, Notifications.CHANNEL_REMINDERS)
		builder.setSmallIcon(R.drawable.ic_mate)
			.setContentTitle(title)
			.setContentText(body)
			.setStyle(Notification.BigTextStyle().bigText(body))
			.setContentIntent(open)
			.setAutoCancel(true)
			.setCategory(Notification.CATEGORY_REMINDER)
			.setPriority(Notification.PRIORITY_HIGH)
			.addAction(Notification.Action.Builder(icon, NotificationLabels.get("snooze", "Snooze"),
				button(context, id, ACTION_SNOOZE, title, body, 1)).build())
			.addAction(Notification.Action.Builder(icon, NotificationLabels.get("dismiss", "Dismiss"),
				button(context, id, ACTION_DISMISS, title, body, 2)).build())
		manager.notify(id.hashCode(), builder.build())
	}

	private fun snooze(context: Context, id: String, title: String, body: String) {
		dismiss(context, id)
		ReminderScheduler.schedule(context, id, System.currentTimeMillis() + SNOOZE_MS, title, body)
	}

	private fun dismiss(context: Context, id: String) {
		val manager = context.getSystemService(NotificationManager::class.java) ?: return
		manager.cancel(id.hashCode())
	}

	private fun button(context: Context, id: String, action: String, title: String, body: String, offset: Int): PendingIntent {
		val intent = Intent(context, ReminderReceiver::class.java).apply {
			this.action = action
			data = android.net.Uri.parse("pocketbuddies://reminder/" + android.net.Uri.encode(id) + "/" + action)
			putExtra(EXTRA_ID, id)
			putExtra(EXTRA_TITLE, title)
			putExtra(EXTRA_BODY, body)
		}
		return PendingIntent.getBroadcast(context, id.hashCode() + offset, intent,
			PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
	}
}
