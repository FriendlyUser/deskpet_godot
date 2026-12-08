package org.godotengine.plugin.android.pocketbuddies

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * A reminder that has rung: the notification library ([code]native/phone_notify[/code]) has put
 * up the phone's notification and sends this to the app. If the floating mate is out, it hops and
 * holds up the same words over the user's other apps; while the app itself is in front the mate in
 * the room says it, and nothing is shown here.
 *
 * Nothing here schedules anything: the alarms are the notification library's, so a reminder rings
 * once.
 */
class ReminderReceiver : BroadcastReceiver() {

	companion object {
		const val ACTION_RANG = "org.godotengine.plugin.android.pocketbuddies.RANG"
		const val EXTRA_TITLE = "title"
		const val EXTRA_TEXT = "text"
	}

	override fun onReceive(context: Context, intent: Intent) {
		if (intent.action != ACTION_RANG) {
			return
		}
		MateOverlayService.showReminder(intent.getStringExtra(EXTRA_TITLE) ?: "",
			intent.getStringExtra(EXTRA_TEXT) ?: "")
	}
}
