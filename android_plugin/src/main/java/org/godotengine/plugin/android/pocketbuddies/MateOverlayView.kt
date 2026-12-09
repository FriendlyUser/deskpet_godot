package org.godotengine.plugin.android.pocketbuddies

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Point
import android.graphics.Rect
import android.graphics.RectF
import android.view.View
import org.json.JSONObject
import java.io.File
import kotlin.math.PI
import kotlin.math.sin
import kotlin.random.Random

/**
 * The mate itself, drawn by the overlay: its pictures as sent from Godot ([MateConfig], written
 * by app/android_background.gd), or a simple mate of its own when there are none (a buddy drawn
 * in code, or no frames that could be read).
 *
 * It walks along the bottom of the screen, rests now and then, hops when petted, dances when
 * tapped twice, and follows the finger while it is carried ([Mood.DRAG]).
 */
class MateOverlayView(context: Context) : View(context) {

	/** What the mate is doing, which decides what it draws and whether it moves. */
	enum class Mood { IDLE, WALK, HOP, DANCE, SLEEP, DRAG }

	/** How fast it walks, in points (dp) a second. */
	private val walkSpeed = 36f

	var config: MateConfig = MateConfig()
		set(value) {
			if (field === value) {
				return
			}
			field.recycle()
			field = value
			requestLayout()
			invalidate()
		}

	var mood: Mood = Mood.IDLE
		private set

	private var facing = 1
	private var moodMs = 0L
	private var moodLimit = 0L
	private var frameMs = 0L

	private val bodyPaint = Paint(Paint.ANTI_ALIAS_FLAG)
	private val eyePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(27, 29, 58) }
	private val whitePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.WHITE }
	private val picturePaint = Paint(Paint.ANTI_ALIAS_FLAG)
	private val sourceRect = Rect()
	private val targetRect = RectF()

	/** How big the overlay window should be for [config], in pixels. */
	fun wantedSize(config: MateConfig): Point {
		val height = heightPx(config)
		return Point((height * 1.5f).toInt().coerceAtLeast(1), (height * 1.7f).toInt().coerceAtLeast(1))
	}

	/** How tall the mate is drawn, in pixels: the height Godot sent (in points), or a usual one. */
	fun heightPx(config: MateConfig): Float {
		val points = if (config.height > 8f) config.height else 120f
		return points * resources.displayMetrics.density
	}

	/**
	 * How long the service may wait before its next step: 30 a second while the mate moves or
	 * plays an animation, ten a second while it only rests (its picture changes every 130 ms at
	 * most), and two a second asleep. Nothing here wakes the phone for a mate that does not move.
	 */
	fun stepIntervalMs(): Long = when (mood) {
		Mood.SLEEP -> 500L
		Mood.IDLE -> 100L
		else -> 33L
	}

	/** Turns to walk [direction] (1 to the right, -1 to the left). */
	fun turn(direction: Int) {
		facing = if (direction < 0) -1 else 1
	}

	/** A happy hop, for a tap or a reminder. */
	fun hop() {
		enter(Mood.HOP, 700)
	}

	/** A short dance, for a double tap or a double tap on the phone's notification. */
	fun dance() {
		enter(Mood.DANCE, 2600)
	}

	/** The finger has picked it up. */
	fun beginDrag() {
		enter(Mood.DRAG, Long.MAX_VALUE)
	}

	/** The finger has let it go: it rests a moment where it was put. */
	fun endDrag() {
		enter(Mood.IDLE, 1200)
	}

	/**
	 * Moves the mood on by [dtMs] milliseconds (called about 30 times a second by the service),
	 * and gives how far it walks this step in pixels, sideways.
	 */
	fun step(dtMs: Long): Float {
		moodMs += dtMs
		frameMs += dtMs
		when (mood) {
			Mood.HOP, Mood.DANCE, Mood.IDLE, Mood.WALK ->
				if (moodMs > moodLimit) {
					if (mood == Mood.IDLE) {
						enter(Mood.WALK, 4200L + Random.nextLong(0, 2600))
					} else {
						enter(Mood.IDLE, 1800L + Random.nextLong(0, 2200))
					}
				}
			else -> {}
		}
		if (mood != Mood.WALK) {
			return 0f
		}
		return facing * walkSpeed * resources.displayMetrics.density * dtMs / 1000f
	}

	private fun enter(mood: Mood, limit: Long) {
		this.mood = mood
		moodMs = 0L
		moodLimit = limit
	}

	override fun onDraw(canvas: Canvas) {
		super.onDraw(canvas)
		val height = heightPx(config)
		val feet = this.height - height * 0.15f
		val hop = if (mood == Mood.HOP) {
			-sin((moodMs / 700.0).coerceIn(0.0, 1.0) * PI).toFloat() * height * 0.35f
		} else {
			0f
		}
		canvas.save()
		canvas.translate(width / 2f, feet + hop)
		if (mood == Mood.DANCE) {
			canvas.rotate(sin(frameMs / 110.0).toFloat() * 8f)
		} else if (mood == Mood.WALK) {
			canvas.rotate(sin(frameMs / 140.0).toFloat() * 2f)
		}
		val pictures = picturesFor()
		if (pictures.isNotEmpty()) {
			drawPictures(canvas, pictures, height)
		} else {
			drawSimpleMate(canvas, height)
		}
		canvas.restore()
	}

	// The pictures to show now: the mood's own clip, or the idle one when it has none.
	private fun picturesFor(): List<Bitmap> {
		val clip = when (mood) {
			Mood.WALK -> "walk"
			Mood.HOP -> "hop"
			Mood.DANCE -> "dance"
			Mood.SLEEP -> "sleep"
			else -> "idle"
		}
		return config.frames[clip] ?: config.frames["idle"] ?: emptyList()
	}

	// Draws one of the pictures, its feet at the origin, facing the way it walks.
	private fun drawPictures(canvas: Canvas, pictures: List<Bitmap>, height: Float) {
		val bitmap = pictures[((frameMs / 130) % pictures.size).toInt()]
		if (bitmap.isRecycled) {
			return
		}
		val scale = height / bitmap.height
		val halfWidth = bitmap.width * scale / 2f
		sourceRect.set(0, 0, bitmap.width, bitmap.height)
		targetRect.set(-halfWidth, -height, halfWidth, 0f)
		picturePaint.isFilterBitmap = !config.pixelArt
		canvas.save()
		canvas.scale(facing.toFloat(), 1f)
		canvas.drawBitmap(bitmap, sourceRect, targetRect, picturePaint)
		canvas.restore()
	}

	// A mate of the app's own: a round body, two eyes, little feet and a mouth. Used when Godot
	// sent no pictures (a buddy drawn in code) so there is always something to see.
	private fun drawSimpleMate(canvas: Canvas, height: Float) {
		val bob = if (mood == Mood.WALK) sin(frameMs / 120.0).toFloat() * height * 0.035f else 0f
		val breath = sin(frameMs / 700.0).toFloat() * height * 0.012f
		val half = height * 0.36f
		val top = -height * 0.86f + bob + breath
		val bottom = -height * 0.06f + bob
		bodyPaint.color = if (config.colour != 0) config.colour else Color.rgb(196, 164, 255)
		canvas.drawOval(RectF(-half, top, half, bottom), bodyPaint)
		// Ears, as a cat's, over the top corners.
		canvas.drawCircle(-half * 0.55f, top + height * 0.02f, height * 0.11f, bodyPaint)
		canvas.drawCircle(half * 0.55f, top + height * 0.02f, height * 0.11f, bodyPaint)
		// Eyes: open, or sleeping (two small lines).
		val eyeY = top + height * 0.34f
		if (mood == Mood.SLEEP) {
			canvas.drawRect(-half * 0.5f, eyeY, -half * 0.15f, eyeY + height * 0.03f, eyePaint)
			canvas.drawRect(half * 0.15f, eyeY, half * 0.5f, eyeY + height * 0.03f, eyePaint)
		} else {
			canvas.drawCircle(-half * 0.34f, eyeY, height * 0.075f, whitePaint)
			canvas.drawCircle(half * 0.34f, eyeY, height * 0.075f, whitePaint)
			val look = if (mood == Mood.DRAG) 0.02f * height else 0f
			canvas.drawCircle(-half * 0.32f, eyeY + look, height * 0.035f, eyePaint)
			canvas.drawCircle(half * 0.36f, eyeY + look, height * 0.035f, eyePaint)
		}
		// A little mouth, and whiskers.
		canvas.drawArc(RectF(-height * 0.06f, eyeY + height * 0.1f, height * 0.06f, eyeY + height * 0.18f), 0f, 180f, false, eyePaint)
		// Feet, stepping as it walks.
		val step = if (mood == Mood.WALK) sin(frameMs / 110.0).toFloat() * height * 0.05f else 0f
		canvas.drawOval(RectF(-half * 0.62f + step, bottom - height * 0.04f, -half * 0.12f + step, bottom + height * 0.06f), bodyPaint)
		canvas.drawOval(RectF(half * 0.12f - step, bottom - height * 0.04f, half * 0.62f - step, bottom + height * 0.06f), bodyPaint)
	}
}

/**
 * The mate as Godot sent it (app/android_background.gd, `mate_config`): its name, how tall it
 * is and its colour, and its pictures, read from the files in [folder], by clip ("idle",
 * "walk", "hop", "dance", "sleep").
 */
class MateConfig {
	var name: String = ""
	var folder: String = ""
	var height: Float = 120f
	var pixelArt: Boolean = false
	var colour: Int = 0
	var frames: Map<String, List<Bitmap>> = emptyMap()

	/**
	 * Reads what Godot sent, as a JSON object (its pictures from [folder]), and takes them in.
	 * [param density] is the screen's (as MateOverlayView draws with): each picture is read at the
	 * smallest size that is still at least as tall as the mate is drawn, so a big picture does
	 * not take its whole size in memory.
	 */
	fun read(json: String, density: Float = 0f) {
		val object_ = try {
			JSONObject(json)
		} catch (problem: Exception) {
			JSONObject()
		}
		name = object_.optString("name")
		folder = object_.optString("folder")
		height = object_.optDouble("height", 120.0).toFloat()
		pixelArt = object_.optBoolean("pixel_art")
		colour = try {
			Color.parseColor(object_.optString("colour"))
		} catch (problem: Exception) {
			0
		}
		val targetHeight = (if (height > 8f) height else 120f) * density
		val read = mutableMapOf<String, List<Bitmap>>()
		val listed = object_.optJSONObject("frames")
		if (listed != null) {
			for (clip in listed.keys()) {
				val names = listed.optJSONArray(clip) ?: continue
				val pictures = mutableListOf<Bitmap>()
				for (i in 0 until names.length()) {
					val file = File(folder, names.optString(i))
					val bitmap = decode(file, targetHeight) ?: continue
					pictures.add(bitmap)
				}
				if (pictures.isNotEmpty()) {
					read[clip] = pictures
				}
			}
		}
		frames = read
	}

	// Reads one picture, sampled down to about [targetHeight] pixels tall: a picture of 1024
	// pixels read for a mate drawn 412 tall takes a quarter of the memory, and so on.
	private fun decode(file: File, targetHeight: Float): Bitmap? {
		val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
		BitmapFactory.decodeFile(file.absolutePath, bounds)
		if (bounds.outWidth <= 0 || bounds.outHeight <= 0) {
			return null
		}
		var sample = 1
		if (targetHeight > 0f) {
			while (bounds.outHeight / (sample * 2) >= targetHeight) {
				sample *= 2
			}
		}
		val options = BitmapFactory.Options().apply {
			inSampleSize = sample
			inPreferredConfig = Bitmap.Config.ARGB_8888
		}
		return BitmapFactory.decodeFile(file.absolutePath, options)
	}

	/** Lets go of the pictures (the view is done with them). */
	fun recycle() {
		for (pictures in frames.values) {
			for (bitmap in pictures) {
				if (!bitmap.isRecycled) {
					bitmap.recycle()
				}
			}
		}
		frames = emptyMap()
	}
}
