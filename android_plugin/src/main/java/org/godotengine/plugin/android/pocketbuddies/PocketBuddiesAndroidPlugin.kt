package org.godotengine.plugin.android.pocketbuddies

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.provider.Settings
import android.util.Log
import android.view.View
import android.widget.Toast
import org.godotengine.godot.Godot
import org.godotengine.godot.plugin.GodotPlugin
import org.godotengine.godot.plugin.UsedByGodot
import java.lang.ref.WeakReference

/**
 * The app's Android plugin, as GDScript sees it: `Engine.get_singleton("PocketBuddiesAndroid")`
 * (see app/android_background.gd, which asks for everything here, and does nothing where it is
 * not there).
 *
 * It looks after the user's permissions, starts and stops the floating mate
 * ([MateOverlayService]), and can send the app to the background or close it for good. The
 * phone's reminder notifications are the notification library's ([code]native/phone_notify[/code]);
 * [ReminderReceiver] only lets the floating mate show one.
 *
 * Every method GDScript may call is marked [UsedByGodot], and its name must match GDScript's
 * exactly (snake_case, no converting).
 */
class PocketBuddiesAndroidPlugin(godot: Godot?) : GodotPlugin(godot) {

	companion object {
		// The activity, held weakly: the notification's Stop button, or the service, may want to
		// close the app's task even while no plugin method is being called.
		private var activityRef: WeakReference<Activity>? = null

		// The place of the app's window on the screen, in screen pixels (read on the UI thread,
		// see measureOrigin). With screen/immersive_mode off Android puts the window below the
		// status bar, and a tap at a button must add that: adb works in screen pixels.
		@Volatile
		private var originX = 0
		@Volatile
		private var originY = 0

		/** Closes the app's task for good, if the activity is still there (from the service). */
		@JvmStatic
		fun finishActivity() {
			val activity = activityRef?.get() ?: return
			// The app's activity is only touched on its own thread (this may come from the
			// floating mate's notification, or from GDScript).
			activity.runOnUiThread {
				if (!activity.isFinishing && !activity.isDestroyed) {
					activity.finishAndRemoveTask()
				}
			}
		}
	}

	override fun getPluginName(): String = "PocketBuddiesAndroid"

	// On the UI thread, whenever the app comes back: its window may have moved (the status bar
	// shown or hidden, the screen turned round).
	override fun onMainResume() {
		super.onMainResume()
		measureOrigin()
	}

	// Reads where the app draws, on the screen. Only on the UI thread: the view tree is its own.
	private fun measureOrigin() {
		val activity = activity ?: return
		val content = activity.findViewById<View>(android.R.id.content) ?: return
		val at = IntArray(2)
		content.getLocationOnScreen(at)
		originX = at[0]
		originY = at[1]
	}

	// The activity, remembered for the service to close the app with. Null while Godot has none.
	private fun keepActivity(): Activity? {
		val activity = activity ?: return null
		activityRef = WeakReference(activity)
		return activity
	}

	// ---- Where the window is --------------------------------------------------------------------

	/**
	 * The top left of the app's window on the screen, as "x,y" in screen pixels: (0,0) when the
	 * app fills the screen (immersive, or a computer), and (0, the status bar's height) when
	 * Android puts the window below the status bar. The places of buttons are logged with it,
	 * for the try-out on a phone, which taps them with adb (screen pixels).
	 */
	@UsedByGodot
	fun content_origin(): String {
		val activity = keepActivity()
		if (activity != null && originX == 0 && originY == 0) {
			// Not read yet: read it on the UI thread, and answer with what is known (the next
			// call, a moment later, has it).
			activity.runOnUiThread { measureOrigin() }
		}
		return "$originX,$originY"
	}

	// ---- The user's permission ------------------------------------------------------------------

	@UsedByGodot
	fun has_overlay_permission(): Boolean {
		val activity = keepActivity() ?: return false
		return Build.VERSION.SDK_INT < Build.VERSION_CODES.M || Settings.canDrawOverlays(activity)
	}

	@UsedByGodot
	fun request_overlay_permission() {
		val activity = keepActivity() ?: return
		if (Build.VERSION.SDK_INT < Build.VERSION_CODES.M || Settings.canDrawOverlays(activity)) {
			return
		}
		val intent = Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:" + activity.packageName))
		activity.runOnUiThread { activity.startActivity(intent) }
	}

	@UsedByGodot
	fun has_notification_permission(): Boolean {
		val activity = keepActivity() ?: return true
		return Build.VERSION.SDK_INT < 33 ||
			activity.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
	}

	@UsedByGodot
	fun request_notification_permission() {
		val activity = keepActivity() ?: return
		if (Build.VERSION.SDK_INT >= 33 && !has_notification_permission()) {
			activity.runOnUiThread {
				activity.requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 0x5042)
			}
		}
	}

	@UsedByGodot
	fun toast(text: String) {
		val activity = keepActivity() ?: return
		activity.runOnUiThread { Toast.makeText(activity, text, Toast.LENGTH_LONG).show() }
	}

	// ---- What the mate is doing -----------------------------------------------------------------

	@UsedByGodot
	fun set_notification_labels(json: String) {
		NotificationLabels.save(activity, json)
	}

	@UsedByGodot
	fun start_background_mate(configJson: String): Boolean {
		val activity = keepActivity() ?: return false
		if (!has_overlay_permission()) {
			Log.i("PocketBuddies", "start_background_mate: no permission to draw over other apps")
			return false
		}
		val intent = Intent(activity, MateOverlayService::class.java).apply {
			action = MateOverlayService.ACTION_START
			putExtra(MateOverlayService.EXTRA_CONFIG, configJson)
		}
		return try {
			if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
				activity.startForegroundService(intent)
			} else {
				activity.startService(intent)
			}
			Log.i("PocketBuddies", "start_background_mate: the service was started")
			true
		} catch (refused: IllegalStateException) {
			// Android may refuse to start a foreground service from the background: the mate
			// then stays in the room, and the button can be tried again in front.
			Log.w("PocketBuddies", "start_background_mate refused: $refused")
			false
		} catch (refused: SecurityException) {
			Log.w("PocketBuddies", "start_background_mate not allowed: $refused")
			false
		}
	}

	@UsedByGodot
	fun stop_background_mate() {
		val activity = keepActivity() ?: return
		activity.stopService(Intent(activity, MateOverlayService::class.java))
	}

	@UsedByGodot
	fun is_background_mate_running(): Boolean = MateOverlayService.running

	@UsedByGodot
	fun set_overlay_visible(shown: Boolean) {
		MateOverlayService.setVisible(shown)
	}

	// ---- Leaving --------------------------------------------------------------------------------

	@UsedByGodot
	fun move_to_background() {
		val activity = keepActivity() ?: return
		activity.runOnUiThread { activity.moveTaskToBack(true) }
	}

	@UsedByGodot
	fun finish_app() {
		MateOverlayService.stopEverything()
		finishActivity()
	}
}
