package org.godotengine.plugin.android.pocketbuddies

import android.app.AlarmManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import org.json.JSONObject

/**
 * The phone's alarms for reminders, one for each thing app/android_background.gd hands over
 * (`schedule_reminder`), and their list in the phone's own storage so they can be put back after
 * a restart ([BootReceiver]).
 *
 * An alarm wakes [ReminderReceiver], which shows the notification and tells the floating mate.
 * Exact alarms are used where Android allows them (it may refuse without a permission); else
 * the alarm is only close to its time, which is better than none.
 */
object ReminderScheduler {
	private const val PREFS = "pocket_buddies_reminders"

	/** Sets (or replaces) the alarm for [id], ringing at [atMs] (Unix time in milliseconds). */
	fun schedule(context: Context, id: String, atMs: Long, title: String, body: String) {
		if (id.isEmpty() || atMs <= System.currentTimeMillis()) {
			return
		}
		val entry = JSONObject()
			.put("at", atMs)
			.put("title", title)
			.put("body", body)
		context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(id, entry.toString()).apply()
		setAlarm(context, id, atMs, title, body)
	}

	/** Takes the alarm for [id] away, and forgets it. */
	fun cancel(context: Context, id: String) {
		val manager = context.getSystemService(Context.ALARM_SERVICE) as? AlarmManager ?: return
		manager.cancel(pending(context, id, PendingIntent.FLAG_UPDATE_CURRENT))
		context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().remove(id).apply()
	}

	/** Takes every alarm of the app away. */
	fun cancelAll(context: Context) {
		val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
		for (id in prefs.all.keys.toList()) {
			cancel(context, id)
		}
		prefs.edit().clear().apply()
	}

	/** Forgets [id] without touching its alarm: it has just rung. */
	fun forget(context: Context, id: String) {
		context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().remove(id).apply()
	}

	/** Sets the alarms that are still to come again, after the phone restarted or the app was updated. */
	fun restore(context: Context) {
		val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
		val now = System.currentTimeMillis()
		for ((id, saved) in prefs.all) {
			val entry = try {
				JSONObject(saved as String)
			} catch (problem: Exception) {
				continue
			}
			val at = entry.optLong("at", 0L)
			if (at <= now) {
				prefs.edit().remove(id).apply()
			} else {
				setAlarm(context, id, at, entry.optString("title"), entry.optString("body"))
			}
		}
	}

	private fun setAlarm(context: Context, id: String, atMs: Long, title: String, body: String) {
		val manager = context.getSystemService(Context.ALARM_SERVICE) as? AlarmManager ?: return
		val intent = Intent(context, ReminderReceiver::class.java).apply {
			action = ReminderReceiver.ACTION_RING
			// Its own address for each reminder, so two never replace each other's alarm.
			data = Uri.parse("pocketbuddies://reminder/" + Uri.encode(id))
			putExtra(ReminderReceiver.EXTRA_ID, id)
			putExtra(ReminderReceiver.EXTRA_TITLE, title)
			putExtra(ReminderReceiver.EXTRA_BODY, body)
		}
		val pending = PendingIntent.getBroadcast(context, id.hashCode(), intent,
			PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
		try {
			when {
				Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && !manager.canScheduleExactAlarms() ->
					manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, atMs, pending)
				Build.VERSION.SDK_INT >= Build.VERSION_CODES.M ->
					manager.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, atMs, pending)
				else -> manager.setExact(AlarmManager.RTC_WAKEUP, atMs, pending)
			}
		} catch (refused: SecurityException) {
			// Exact alarms are not allowed here: a little late is better than nothing.
			manager.set(AlarmManager.RTC_WAKEUP, atMs, pending)
		}
	}

	private fun pending(context: Context, id: String, flags: Int): PendingIntent {
		val intent = Intent(context, ReminderReceiver::class.java).apply {
			action = ReminderReceiver.ACTION_RING
			data = Uri.parse("pocketbuddies://reminder/" + Uri.encode(id))
		}
		return PendingIntent.getBroadcast(context, id.hashCode(), intent,
			flags or PendingIntent.FLAG_IMMUTABLE)
	}
}
