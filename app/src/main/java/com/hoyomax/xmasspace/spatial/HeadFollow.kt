package com.hoyomax.xmasspace.spatial

import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.sqrt

/** Coordinates in stage metres. Velocity prediction is purposefully shorter than the lost-face grace time. */
internal class HeadFollow {
    var x = 0f; private set
    var y = 0f; private set
    var z = 0f; private set
    var vx = 0f; private set
    var vy = 0f; private set
    var vz = 0f; private set
    var moving = false; private set
    private var quiet = 0f
    private var suspect = false
    private var lastX = 0f
    private var lastY = 0f
    private var lastZ = 0f
    private var lastT = 0L
    private var stepX = 0f
    private var stepY = 0f
    private var stepZ = 0f
    private var streak = 0
    private var lastSpeed = 0f

    fun reset(px: Float, py: Float, pz: Float, capture: Long) {
        x = px; y = py; z = pz
        lastX = px; lastY = py; lastZ = pz
        vx = 0f; vy = 0f; vz = 0f
        lastT = capture
        stepX = 0f; stepY = 0f; stepZ = 0f
        streak = 0; lastSpeed = 0f
        quiet = 0f; moving = false; suspect = false
    }

    fun advance(px: Float, py: Float, pz: Float, capture: Long, range: Float, trust: Float): Boolean {
        if (capture <= lastT || !px.isFinite() || !py.isFinite() || !pz.isFinite()) return false
        val dt = (capture - lastT) * 1e-9f
        if (dt > .16f || lastT == 0L) {
            reset(px, py, pz, capture)
            return true
        }
        val dx = px - x; val dy = py - y; val dz = pz - z
        val d = sqrt(dx * dx + dy * dy + dz * dz)
        val noise = (.011f * range).coerceIn(.010f, .019f)
        if (d > .055f + dt * 2.9f && !suspect) {
            suspect = true
            return false
        }
        suspect = false
        lastT = capture
        val invDt = 1f / dt.coerceAtLeast(.012f)
        val sx = (px - lastX) * invDt
        val sy = (py - lastY) * invDt
        val sz = (pz - lastZ) * invDt
        lastX = px; lastY = py; lastZ = pz
        // A stationary face can produce a one-frame landmark displacement larger
        // than the dead band. Require direction agreement before predicting. For
        // deliberate slow motion, do not wait for a full 22 mm error to accumulate.
        val rateNow = sqrt(sx*sx + sy*sy + sz*sz)
        val consistent = dt < .095f && rateNow > .052f && lastSpeed > .052f &&
            sx*stepX + sy*stepY + sz*stepZ > .65f * rateNow * lastSpeed
        val prior = lastSpeed
        streak = if (consistent) minOf(5, streak + 1) else 0
        lastSpeed = rateNow
        stepX = sx; stepY = sy; stepZ = sz
        val translating = streak >= 1 && d > noise*.85f && trust > .55f &&
            (sx*dx + sy*dy + sz*dz) > .55f * rateNow * d
        val sustained = d*d - (sx*dx + sy*dy + sz*dz) / invDt > d * noise * .8f
        if (!moving && !translating && (d < noise * 1.15f || (d < .055f && !sustained))) {
            vx = 0f; vy = 0f; vz = 0f
            return true
        }
        if (translating || (d > noise * 2.25f && trust > .28f && (d >= .055f || sustained))) {
            moving = true
        }
        quiet = if (translating || d > .055f) 0f else quiet + dt
        if (quiet > .075f && d < noise * 1.8f) moving = false
        val speed = ((d - noise) / (.028f + noise)).coerceIn(0f, 1f)
        val rate = when {
            !moving -> 4.5f
            translating -> 40f + 40f * speed
            else -> 20f + 60f * speed
        }
        val k = 1f - exp(-rate * dt * trust)
        x += dx * k; y += dy * k; z += dz * k
        val gain = if (moving) (1f - exp(-dt * 35f)) else 1f
        // Limit the contribution of a suddenly faster landmark to the prediction.
        // A reversal, a stop, or an old exposure cancels the lead immediately.
        val ramp = if (translating && sx*vx + sy*vy + sz*vz >= 0f)
            minOf(1f, prior*1.5f/rateNow, rateNow/.28f) * trust else 0f
        fun velocity(old: Float, raw: Float): Float {
            if (ramp == 0f || old * raw < 0f || abs(raw) < .060f) return 0f
            return old + (raw.coerceIn(-1.6f, 1.6f) * ramp - old) * gain
        }
        vx = velocity(vx, sx); vy = velocity(vy, sy); vz = velocity(vz, sz)
        return true
    }

    fun horizon(now: Long): Float {
        val age = (now - lastT).coerceAtLeast(0L) * 1e-9f
        if (age > .15f) return 0f
        val speed = sqrt(vx * vx + vy * vy + vz * vz)
        return minOf(age + .011f, .078f, .051f / speed.coerceAtLeast(.01f))
    }
}

internal object ExposureClock {
    // The 6.3 Space Pro timestamp readback has four INT32 channels. Validate clock domains
    // against the app's monotonic clock before interpolating the HMD transformation.
    fun resolve(low: Long, high: Long, now: Long): Long? {
        if (now - low in 0..2_000_000_000L) return low
        val seconds = low ushr 32
        val nanos = high ushr 32
        if (nanos >= 1_000_000_000L) return null
        val time = seconds * 1_000_000_000L + nanos
        return time.takeIf { it > 0 && now - it in 0..2_000_000_000L }
    }
}

internal object HeadSizing {
    fun remoteWeight(depth: Float): Float {
        val t = ((depth-1f)/1.2f).coerceIn(0f,1f)
        return t*t*(3f-2f*t)
    }

    /** Estimate once per wearer from measured range, not from the current filtered hat distance. */
    fun estimate(eyeSpan: Float, box: Float, focal: Float, yawCos: Float, distance: Float): Float {
        val ipdRatio = eyeSpan * distance / (focal * .063f * yawCos.coerceAtLeast(.75f))
        val widthRatio = box * distance / (focal * .164f)
        return (.48f * ipdRatio + .52f * widthRatio).coerceIn(.86f, 1.22f)
    }
}
