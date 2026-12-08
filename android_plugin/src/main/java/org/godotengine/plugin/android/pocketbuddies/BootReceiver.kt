package org.godotengine.plugin.android.pocketbuddies

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * Puts the reminders' alarms back after the phone restarts or the app is updated: Android
 * forgets every alarm then, but [ReminderScheduler] kept their list.
 */
class BootReceiver : BroadcastReceiver() {
	override fun onReceive(context: Context, intent: Intent) {
		if (intent.action == Intent.ACTION_BOOT_COMPLETED || intent.action == Intent.ACTION_MY_PACKAGE_REPLACED) {
			ReminderScheduler.restore(context)
		}
	}
}
