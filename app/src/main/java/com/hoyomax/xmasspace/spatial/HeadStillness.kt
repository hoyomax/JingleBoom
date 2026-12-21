package com.hoyomax.xmasspace.spatial

import kotlin.math.abs
import kotlin.math.roundToInt

/**
 * Evidence of stillness independent of the landmark regressor. Compare against a
 * fixed reference until motion, not the previous frame (which loses slow pans).
 * Keep a sparse green-channel sample per slot, in memory only.
 */
internal class HeadStillness(private val width: Int, private val height: Int) {
    private val reference = IntArray(17 * 15)
    private val current = IntArray(reference.size)
    private var cx = 0
    private var cy = 0
    private var radius = 0
    private var mean = 0
    private var contrast = 0
    private var last = 0L
    private var samples = 0
    var locked = false
        private set

    fun reset() {
        last = 0L
        samples = 0
        locked = false
    }

    private fun read(image: IntArray): Int {
        var n = 0
        var total = 0
        for (y in -7..7) {
            var p = (cy + y * radius) * width + cx - radius * 8
            repeat(17) {
                val g = (((image[p] ushr 8) and 255) + ((image[p+1] ushr 8) and 255) +
                    ((image[p+width] ushr 8) and 255) + ((image[p+width+1] ushr 8) and 255)) / 4
                current[n++] = g
                total += g
                p += radius
            }
        }
        return total / current.size
    }

    fun stationary(image: IntArray, time: Long, x: Float, y: Float, span: Float): Boolean {
        if (span < 48f || !x.isFinite() || !y.isFinite() || !span.isFinite()) {
            reset()
            return false
        }
        if (last != 0L && time-last in 1..115_000_000L &&
            abs(x-cx) < span*.14f && abs(y-cy) < span*.14f) {
            val shift = read(image) - mean
            var error = 0
            var changed = 0
            for (i in current.indices) {
                val d = abs(current[i] - reference[i] - shift)
                error += minOf(d,40)
                if (d >= 16) changed++
            }
            val tolerance = (contrast * .19f).coerceIn(3.6f,6.3f)
            if (abs(shift) <= 18 && error < tolerance * current.size && changed <= 22) {
                last = time
                samples = minOf(3, samples+1)
                locked = samples >= 2
                return locked
            }
        }
        reset()
        cx = x.roundToInt()
        cy = y.roundToInt()
        radius = (span / 25f).roundToInt().coerceIn(2,10)
        if (cx !in radius*8 until width-radius*8-1 || cy !in radius*7 until height-radius*7-1) return false
        mean = read(image)
        var texture = 0
        for (i in current.indices) texture += abs(current[i] - mean)
        contrast = texture / current.size
        if (contrast < 10) return false
        current.copyInto(reference)
        last = time
        return false
    }
}
