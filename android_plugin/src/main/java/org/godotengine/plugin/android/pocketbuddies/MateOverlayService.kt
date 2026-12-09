package org.godotengine.plugin.android.pocketbuddies

import android.app.Notification
import android.app.PendingIntent
import android.app.Service
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ServiceInfo
import android.content.res.Configuration
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.Point
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.Icon
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.TextView
import kotlin.math.hypot

/**
 * The mate that walks over the user's other apps, kept running while the Godot app is in the
 * background: a foreground service (Android closes a plain service in the background) with a
 * small floating window of its own ([MateOverlayView]).
 *
 * The window is only as big as the mate, and is not focusable, so touches everywhere else go to
 * whatever is under it: the rest of the screen is click-through, as on the desktop app. The
 * mate can be tapped (a hop, or a double tap to open the app), carried with a finger (released
 * over the close mark at the bottom it closes the mate and the app), and walked along the
 * bottom of the screen by itself.
 *
 * Its ongoing notification has a Stop button that closes both the mate and the app's task:
 * app/android_background.gd starts it, and asks it to show or hide (while the app is in front
 * the mate would be there twice).
 */
class MateOverlayService : Service() {

	companion object {
		const val ACTION_START = "org.godotengine.plugin.android.pocketbuddies.START"
		const val ACTION_STOP = "org.godotengine.plugin.android.pocketbuddies.STOP"
		const val ACTION_STOP_AND_CLOSE = "org.godotengine.plugin.android.pocketbuddies.STOP_AND_CLOSE"
		const val EXTRA_CONFIG = "config"
		private const val NOTIFICATION_ID = 4712

		/** True while the service runs (the plugin answers `is_background_mate_running` with it). */
		@Volatile
		var running: Boolean = false
			private set

		@Volatile
		private var instance: MateOverlayService? = null

		// What the app last asked for: the service may not have been made yet when it asks
		// (Android makes it a moment after it is started), and it starts the way it was asked.
		@Volatile
		private var wantedShown = true

		/** Shows or hides the mate, without stopping the service. */
		@JvmStatic
		fun setVisible(shown: Boolean) {
			wantedShown = shown
			instance?.setShown(shown)
		}

		/**
		 * Has the mate hop and hold up [title] and [body]. False when the service is not running,
		 * or the mate is hidden (the app itself is in front, and its room says the reminder).
		 */
		@JvmStatic
		fun showReminder(title: String, body: String): Boolean {
			val service = instance ?: return false
			if (!service.shown) {
				return false
			}
			service.mate?.hop()
			service.showBubble(title, body)
			return true
		}

		/** Stops the service now (and takes its notification away). */
		@JvmStatic
		fun stopEverything() {
			instance?.shutDown()
		}
	}

	private val handler = Handler(Looper.getMainLooper())
	private lateinit var windowManager: WindowManager
	private var mate: MateOverlayView? = null
	private var mateParams: WindowManager.LayoutParams? = null
	private var bubbleView: TextView? = null
	private var closeMark: View? = null
	private var closeParams: WindowManager.LayoutParams? = null

	private var config = MateConfig()
	private var shown = true
	private var dragging = false
	private var lastStep = 0L
	private var lastTap = 0L
	private var downX = 0f
	private var downY = 0f
	private var fromX = 0
	private var fromY = 0
	private var screen = android.graphics.Rect()
	private var floor = 0
	// Whether the screen is on: nothing is drawn or moved while it is off (Android tells us when
	// it changes; until then, what the power manager says).
	private var screenOn = true

	// One step of the mate, at the rate the view asks for: 30 a second while it walks or plays an
	// animation, slower while it only rests, and not at all while it is hidden (the app is in
	// front) or the screen is off, so a foreground service does not wake the phone for nothing.
	private val step = object : Runnable {
		override fun run() {
			if (!running || !shown || !screenOn) {
				return
			}
			val now = SystemClock.uptimeMillis()
			val dt = (now - lastStep).coerceIn(0L, 100L)
			lastStep = now
			move(dt)
			handler.postDelayed(this, mate?.stepIntervalMs() ?: 33L)
		}
	}

	// The screen going off and on again, while the service runs.
	private val screenReceiver = object : BroadcastReceiver() {
		override fun onReceive(context: Context?, intent: Intent?) {
			when (intent?.action) {
				Intent.ACTION_SCREEN_OFF -> screenOn = false
				Intent.ACTION_SCREEN_ON -> screenOn = true
				else -> return
			}
			updateStep()
		}
	}

	override fun onBind(intent: Intent?): IBinder? = null

	override fun onCreate() {
		super.onCreate()
		instance = this
		running = true
		windowManager = getSystemService(Context.WINDOW_SERVICE) as WindowManager
		measureScreen()
		val power = getSystemService(Context.POWER_SERVICE) as PowerManager
		screenOn = power.isInteractive
		val screenChanges = IntentFilter().apply {
			addAction(Intent.ACTION_SCREEN_ON)
			addAction(Intent.ACTION_SCREEN_OFF)
		}
		if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
			registerReceiver(screenReceiver, screenChanges, Context.RECEIVER_NOT_EXPORTED)
		} else {
			@Suppress("DEPRECATION")
			registerReceiver(screenReceiver, screenChanges)
		}
		Notifications.ensureChannels(this)
		startForegroundSafely(buildNotification())
		addMate()
		setShown(wantedShown)
		updateStep()
	}

	override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
		when (intent?.action) {
			ACTION_STOP -> {
				shutDown()
				return START_NOT_STICKY
			}
			ACTION_STOP_AND_CLOSE -> {
				shutDown()
				PocketBuddiesAndroidPlugin.finishActivity()
				return START_NOT_STICKY
			}
			ACTION_START -> readConfig(intent.getStringExtra(EXTRA_CONFIG) ?: "{}")
		}
		return START_STICKY
	}

	override fun onConfigurationChanged(newConfig: Configuration) {
		super.onConfigurationChanged(newConfig)
		measureScreen()
		if (dragging) {
			return
		}
		val params = mateParams ?: return
		params.y = (floor - params.height).coerceAtLeast(0)
		mate?.let { windowManager.updateViewLayout(it, params) }
	}

	override fun onDestroy() {
		handler.removeCallbacksAndMessages(null)
		try {
			unregisterReceiver(screenReceiver)
		} catch (problem: IllegalArgumentException) {
			// It was not registered any more.
		}
		removeBubble()
		removeCloseMark()
		mate?.let { view ->
			view.config.recycle()
			try {
				windowManager.removeView(view)
			} catch (problem: IllegalArgumentException) {
				// It was not on the screen any more.
			}
		}
		mate = null
		mateParams = null
		stopForeground(STOP_FOREGROUND_REMOVE)
		running = false
		instance = null
		super.onDestroy()
	}

	// ---- The window ------------------------------------------------------------------------------

	private fun measureScreen() {
		screen = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
			windowManager.currentWindowMetrics.bounds
		} else {
			@Suppress("DEPRECATION")
			val metrics = resources.displayMetrics
			android.graphics.Rect(0, 0, metrics.widthPixels, metrics.heightPixels)
		}
		// Above the navigation bar: the mate walks on the floor, not under the buttons.
		floor = screen.bottom - dp(64)
	}

	private fun addMate() {
		val view = MateOverlayView(this)
		mate = view
		val size = view.wantedSize(config)
		val params = WindowManager.LayoutParams(
			size.x,
			size.y,
			overlayType(),
			WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
				WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or
				WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
			PixelFormat.TRANSLUCENT
		).apply {
			gravity = Gravity.TOP or Gravity.START
			x = screen.width() / 3
			y = floor - size.y
		}
		mateParams = params
		view.setOnTouchListener { _, event -> touch(event) }
		try {
			windowManager.addView(view, params)
		} catch (refused: Exception) {
			// The user has not allowed drawing over other apps after all: there is nothing to do.
			stopSelf()
		}
	}

	private fun overlayType(): Int {
		return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
			WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
		} else {
			@Suppress("DEPRECATION")
			WindowManager.LayoutParams.TYPE_PHONE
		}
	}

	private fun readConfig(json: String) {
		val view = mate ?: return
		val params = mateParams ?: return
		val next = MateConfig()
		next.read(json, resources.displayMetrics.density)
		config = next
		view.config = next
		val size = view.wantedSize(next)
		params.width = size.x
		params.height = size.y
		params.y = (floor - size.y).coerceAtLeast(0)
		windowManager.updateViewLayout(view, params)
		val manager = getSystemService(android.app.NotificationManager::class.java)
		manager?.notify(NOTIFICATION_ID, buildNotification())
	}

	/**
	 * Shows or hides the mate: hidden while the app itself is in front. Called from the Godot
	 * thread (GDScript, through the plugin), so the view and the window are only touched on the
	 * main thread: this one keeps the state, and the handler does it.
	 */
	private fun setShown(on: Boolean) {
		if (shown == on) {
			return
		}
		shown = on
		handler.post { showView(on) }
		updateStep()
	}

	// Puts the mate's window on the screen, or takes it off, and lets touches through when it is
	// off. On the main thread.
	private fun showView(on: Boolean) {
		val view = mate ?: return
		val params = mateParams ?: return
		val base = WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
			WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or
			WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL
		params.flags = if (on) base else base or WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE
		view.visibility = if (on) View.VISIBLE else View.INVISIBLE
		windowManager.updateViewLayout(view, params)
	}

	/**
	 * Starts, stops or slows the step loop for what is going on now: it runs while the mate is
	 * shown, the screen is on and it is not being carried, and not otherwise. Called whenever one
	 * of those changes.
	 */
	private fun updateStep() {
		handler.removeCallbacks(step)
		if (!running || !shown || !screenOn || dragging) {
			return
		}
		lastStep = SystemClock.uptimeMillis()
		handler.post(step)
	}

	private fun move(dtMs: Long) {
		val view = mate ?: return
		val params = mateParams ?: return
		if (dragging || !shown) {
			return
		}
		val walked = view.step(dtMs)
		if (walked != 0f) {
			var middle = params.x + params.width / 2f + walked
			val half = params.width / 2f
			if (middle < half) {
				middle = half
				view.turn(1)
			} else if (middle > screen.width() - half) {
				middle = screen.width() - half
				view.turn(-1)
			}
			// The window is only moved when it really moves (a pixel at least): each move is a
			// call into the window manager, which another process does.
			val left = (middle - half).toInt()
			if (left != params.x || floor - params.height != params.y) {
				params.x = left
				params.y = floor - params.height
				windowManager.updateViewLayout(view, params)
			}
		}
		view.invalidate()
	}

	// ---- Touch ------------------------------------------------------------------------------------

	private fun touch(event: MotionEvent): Boolean {
		val params = mateParams ?: return false
		val view = mate ?: return false
		when (event.actionMasked) {
			MotionEvent.ACTION_DOWN -> {
				downX = event.rawX
				downY = event.rawY
				fromX = params.x
				fromY = params.y
				dragging = false
				return true
			}
			MotionEvent.ACTION_MOVE -> {
				if (!dragging && hypot(event.rawX - downX, event.rawY - downY) > dp(8)) {
					dragging = true
					updateStep()  // (the mate does not walk while it is carried)
					view.beginDrag()
					showCloseMark()
				}
				if (dragging) {
					params.x = (fromX + event.rawX - downX).toInt().coerceIn(0, (screen.width() - params.width).coerceAtLeast(0))
					params.y = (fromY + event.rawY - downY).toInt().coerceIn(0, (screen.height() - params.height).coerceAtLeast(0))
					windowManager.updateViewLayout(view, params)
				}
				return true
			}
			MotionEvent.ACTION_UP -> {
				if (dragging) {
					dragging = false
					view.endDrag()
					removeCloseMark()
					if (overCloseMark(params)) {
						shutDown()
						PocketBuddiesAndroidPlugin.finishActivity()
					} else {
						params.y = floor - params.height
						windowManager.updateViewLayout(view, params)
						updateStep()
					}
				} else {
					val now = SystemClock.uptimeMillis()
					if (now - lastTap < 350) {
						openApp()
					} else {
						view.hop()
					}
					lastTap = now
				}
				return true
			}
			MotionEvent.ACTION_CANCEL -> {
				if (dragging) {
					dragging = false
					view.endDrag()
					removeCloseMark()
					updateStep()
				}
				return true
			}
		}
		return false
	}

	// ---- The close mark (only while carrying the mate) ---------------------------------------------

	private fun showCloseMark() {
		removeCloseMark()
		val mark = CloseMark(this)
		val size = dp(80)
		val params = WindowManager.LayoutParams(
			size, size, overlayType(),
			WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
				WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE or
				WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
			PixelFormat.TRANSLUCENT
		).apply {
			gravity = Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL
			y = dp(40)
		}
		closeMark = mark
		closeParams = params
		windowManager.addView(mark, params)
	}

	private fun removeCloseMark() {
		val mark = closeMark ?: return
		try {
			windowManager.removeView(mark)
		} catch (problem: IllegalArgumentException) {
			// Already gone.
		}
		closeMark = null
		closeParams = null
	}

	private fun overCloseMark(params: WindowManager.LayoutParams): Boolean {
		val mark = closeParams ?: return false
		val centreX = params.x + params.width / 2f
		val centreY = params.y + params.height / 2f
		val targetX = (screen.width() - mark.width) / 2f + mark.width / 2f
		val targetY = screen.height() - mark.y - mark.height / 2f
		return hypot(centreX - targetX, centreY - targetY) < dp(70)
	}

	// ---- The words above its head -------------------------------------------------------------------

	private fun showBubble(title: String, body: String) {
		removeBubble()
		val mate = mateParams ?: return
		val text = TextView(this).apply {
			setTextColor(Color.WHITE)
			textSize = 14f
			setPadding(dp(12), dp(8), dp(12), dp(8))
			background = GradientDrawable().apply {
				setColor(Color.argb(235, 27, 29, 58))
				cornerRadius = dp(10).toFloat()
				setStroke(dp(2), Color.rgb(255, 209, 102))
			}
			this.text = if (title.isEmpty()) body else "$title\n$body"
			maxWidth = dp(260)
		}
		val params = WindowManager.LayoutParams(
			WindowManager.LayoutParams.WRAP_CONTENT,
			WindowManager.LayoutParams.WRAP_CONTENT,
			overlayType(),
			WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
				WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE or
				WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
			PixelFormat.TRANSLUCENT
		).apply {
			gravity = Gravity.TOP or Gravity.START
			x = mate.x.coerceIn(0, (screen.width() - dp(280)).coerceAtLeast(0))
			y = (mate.y - dp(70)).coerceAtLeast(0)
		}
		bubbleView = text
		windowManager.addView(text, params)
		handler.postDelayed({ removeBubble() }, 8000L)
	}

	private fun removeBubble() {
		val view = bubbleView ?: return
		try {
			windowManager.removeView(view)
		} catch (problem: IllegalArgumentException) {
			// Already gone.
		}
		bubbleView = null
	}

	// ---- Opening the app, and stopping -------------------------------------------------------------

	private fun openApp() {
		val intent = packageManager.getLaunchIntentForPackage(packageName) ?: return
		intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_REORDER_TO_FRONT)
		startActivity(intent)
	}

	private fun shutDown() {
		handler.removeCallbacksAndMessages(null)
		stopForeground(STOP_FOREGROUND_REMOVE)
		stopSelf()
	}

	private fun startForegroundSafely(notification: Notification) {
		when {
			Build.VERSION.SDK_INT >= 34 -> startForeground(NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
			Build.VERSION.SDK_INT >= 29 -> startForeground(NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MANIFEST)
			else -> startForeground(NOTIFICATION_ID, notification)
		}
	}

	private fun buildNotification(): Notification {
		NotificationLabels.load(this)
		val open = PendingIntent.getActivity(this, 0, packageManager.getLaunchIntentForPackage(packageName),
			PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
		val stop = PendingIntent.getService(this, 1,
			Intent(this, MateOverlayService::class.java).setAction(ACTION_STOP_AND_CLOSE),
			PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
		val icon = Icon.createWithResource(this, R.drawable.ic_mate)
		val name = config.name.ifEmpty { NotificationLabels.get("floating_channel", "Floating mate") }
		return Notifications.builder(this, Notifications.CHANNEL_MATE)
			.setSmallIcon(R.drawable.ic_mate)
			.setContentTitle(name)
			.setContentText(NotificationLabels.get("floating", ""))
			.setContentIntent(open)
			.setOngoing(true)
			.setCategory(Notification.CATEGORY_SERVICE)
			.addAction(Notification.Action.Builder(icon, NotificationLabels.get("stop", "Stop"), stop).build())
			.build()
	}

	private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}

/** The red mark, with a cross on it, that the mate is dropped on to close it. */
class CloseMark(context: Context) : View(context) {
	private val paint = Paint(Paint.ANTI_ALIAS_FLAG)

	override fun onDraw(canvas: Canvas) {
		super.onDraw(canvas)
		val radius = minOf(width, height) * 0.38f
		paint.color = Color.argb(220, 180, 40, 60)
		canvas.drawCircle(width / 2f, height / 2f, radius, paint)
		paint.color = Color.WHITE
		paint.strokeWidth = radius * 0.16f
		paint.strokeCap = Paint.Cap.ROUND
		val arm = radius * 0.45f
		canvas.drawLine(width / 2f - arm, height / 2f - arm, width / 2f + arm, height / 2f + arm, paint)
		canvas.drawLine(width / 2f + arm, height / 2f - arm, width / 2f - arm, height / 2f + arm, paint)
	}
}
