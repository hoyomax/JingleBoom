package com.hoyomax.xmasspace.spatial

import kotlin.math.abs
import kotlin.math.roundToInt

/** One transient, coarse image patch per confirmed head. No bitmap copies or persistence.
 * Used only during short detector gaps, never to acquire a wearer or measure range. */
internal class CrownPatch(private val width: Int, private val height: Int) {
    private val samples = IntArray(15 * 15)
    private var step = 1
    private var x = 0
    private var y = 0
    private var originX = 0
    private var originY = 0
    private var reference = 0L
    private var lastSeen = 0L
    private var eyeX = 0f
    private var eyeY = 0f
    val u get() = eyeX + (x - originX)
    val v get() = eyeY + (y - originY)
    private fun inside(px: Int, py: Int) =
        px in 7 * step until width - 7 * step && py in 7 * step until height - 7 * step

    fun remember(pixels: IntArray, time: Long, cx: Float, cy: Float, span: Float, ex: Float, ey: Float,small:Boolean=false) {
        reference = 0L
        x = cx.roundToInt(); y = cy.roundToInt()
        step = (span / 18f).roundToInt().coerceIn(if(small)1 else 2, 10)
        if (span < (if(small)20f else 40f) || !inside(x, y)) return
        var sum = 0
        var squares = 0
        var index = 0
        for (j in -7..7) {
            var i = (y + j * step) * width + x - 7 * step
            repeat(15) {
                val intensity = (pixels[i] ushr 8) and 255
                i += step
                samples[index++] = intensity
                sum += intensity
                squares += intensity * intensity
            }
        }
        val mean = sum / samples.size
        if (squares / samples.size - mean * mean < 18 * 18) return
        reference = time
        lastSeen = time
        originX = x; originY = y
        eyeX = ex; eyeY = ey
    }

    private fun error(pixels: IntArray, px: Int, py: Int, limit: Int): Int {
        if (!inside(px, py)) return Int.MAX_VALUE
        var cost = 0
        var index = 0
        for (j in -7..7) {
            var i = (py + j * step) * width + px - 7 * step
            repeat(15) {
                cost += abs(((pixels[i] ushr 8) and 255) - samples[index++])
                i += step
            }
            if (cost >= limit) break
        }
        return cost
    }

    fun match(pixels: IntArray, time: Long, asyncBox:Boolean=false): Boolean {
        val maxGap=if(asyncBox && lastSeen==reference)660_000_000L else 145_000_000L
        if (reference == 0L || time - reference !in 1..850_000_000L || time - lastSeen !in 1..maxGap) return false
        var best = 19 * samples.size
        var bx = x
        var by = y
        val stride = step.coerceIn(2, 5)
        // Search the previous location first, with a fine pass around the best coarse hit.
        for (pass in 0..1) {
            val cx = bx; val cy = by
            val inc = if (pass == 0) stride else 1
            val radius = if (pass == 0) stride * 6 else stride - 1
            for (dy in -radius..radius step inc) for (dx in -radius..radius step inc) {
                val px = cx + dx; val py = cy + dy
                val difference = error(pixels, px, py, best)
                if (difference >= best) continue
                val cost = difference + (abs(px - x) + abs(py - y)) * 5
                if (cost < best) {
                    best = cost
                    bx = px; by = py
                }
            }
        }
        if (best >= 19 * samples.size) return false
        x = bx; y = by
        lastSeen = time
        return true
    }
}
