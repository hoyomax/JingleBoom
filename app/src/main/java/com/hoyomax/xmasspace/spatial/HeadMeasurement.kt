package com.hoyomax.xmasspace.spatial

import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min

/** The detector's roll is in the *image plane*, including on a face in profile.
 * Rz(roll) Ry(yaw) Rx(-pitch). Columns are right, up and forward in camera space. */
internal class HeadBasis(yaw: Float, pitch: Float, roll: Float) {
    private val cy = kotlin.math.cos(yaw)
    private val sy = kotlin.math.sin(yaw)
    private val cp = kotlin.math.cos(pitch)
    private val sp = kotlin.math.sin(pitch)
    private val cr = kotlin.math.cos(roll)
    private val sr = kotlin.math.sin(roll)
    val r00 = cr * cy
    val r10 = sr * cy
    val r20 = -sy
    val r01 = -cr * sy * sp - sr * cp
    val r11 = -sr * sy * sp + cr * cp
    val r21 = -cy * sp
    val r02 = cr * sy * cp - sr * sp
    val r12 = sr * sy * cp + cr * sp
    val r22 = cy * cp
}

/** A single detector hit on a profile, poster or glasses must not acquire a hat.
 * Only full landmark observations can count. Patch matches never enter this gate. */
internal class FaceConfirmation {
    private var hits = 0
    private var previous = 0L
    private var lastYaw = 0f
    private var lastRoll = 0f
    val ready get() = hits >= 3

    fun reset() { hits = 0; previous = 0L }

    fun observe(time: Long, yaw: Float, roll: Float, sameTrack:Boolean=false) {
        if (time <= previous) return
        // Two consistent full landmark detections carrying the same detector ID
        // can span a slow inference cycle. Never count a repeated camera exposure.
        val pair=sameTrack && hits>0 && time-previous in 20_000_000L..340_000_000L &&
            abs(yaw-lastYaw)<.32f && abs(roll-lastRoll)<.26f
        val continuous = pair || time - previous <= 180_000_000L &&
            abs(yaw - lastYaw) < .55f && abs(roll - lastRoll) < .45f
        if (!continuous && (!ready || time - previous > 850_000_000L)) hits = 0
        previous = time
        lastYaw = yaw
        lastRoll = roll
        // Do not acquire a new wearer from a saturated roll estimate. Keep a
        // confirmed wearer through the same tilt, even if their detector ID changes.
        if (!ready && (abs(roll) >= .94f || (abs(yaw) > .94f && abs(roll) > .75f))) {
            hits = 0
            return
        }
        hits = if(pair)3 else min(3, hits + 1)
    }
}

/** Reject an isolated bad match without averaging a long history of stale samples. */
internal class ThreeSamples {
    private var a = 0f
    private var b = 0f
    fun reset(v: Float) { a = v; b = v }
    fun median(v: Float): Float {
        val m = max(min(a, b), min(max(a, b), v))
        a = b
        b = v
        return m
    }
}

/** Camera Z in metres. A missing stereo probe is not evidence of motion.
 * Box range uses the detector crop (including hair/margins), not anatomical face width.
 * Its ratio to the same person's last reliable observation supports motion during dropouts. */
internal class HeadRange {
    var value = 0f; private set
    private val boxes = ThreeSamples()
    private val stereo = ThreeSamples()
    private var refBox = 0f
    private var refDistance = 0f
    private var missed = 0
    private var previousBox = 0f
    private var trend = 0
    private var lastChange = 0f
    private var quiet = 0
    private var calibrated = false
    private var largeDeltaFrames = 0
    private var scaleDirection = 0
    private var catchingUp = false
    private var lastRelative = 0f
    private var lastStep = 0f
    private var flowAge = 0f
    private var flowTravel = 0f
    private var flowSamples = 0
    private var moving = false

    companion object {
        fun initial(box: Float, metric: Float) =
            if (metric in box * .78f..box * 1.24f) metric else box
    }

    fun reset(box: Float, metric: Float) {
        value = initial(box, metric)
        boxes.reset(box)
        previousBox = box
        trend = 0
        lastChange = 0f
        quiet = 0
        stereo.reset(value)
        calibrated = value == metric
        largeDeltaFrames = 0
        catchingUp = false
        scaleDirection = 0
        lastRelative = value
        lastStep = 0f
        flowTravel = 0f
        flowSamples = 0
        flowAge = 0f
        refBox = box
        refDistance = value
        missed = 0
        moving = false
    }

    fun update(box: Float, metric: Float, dt: Float, trust: Float, oblique: Boolean = false,
               turning: Boolean = false): Float {
        if (!box.isFinite() || box <= 0f || trust <= 0f) return value
        // A turned face has ambiguous disparity. Hold the range through a turn,
        // but reacquire if a changed face scale persists (walking up to the viewer).
        val gross = box * refDistance / refBox
        val deltaRatio = gross / value - 1f
        val sign = when {
            deltaRatio < -.14f -> -1
            deltaRatio > .22f -> 1
            else -> 0
        }
        // Detect *motion* separately from a stationary change in detector crop.
        // During a sweep the face keeps shrinking, so waiting for five similar
        // distances before reacting is exactly what leaves a hat floating in front.
        val previous = lastRelative
        val step = gross - previous
        lastRelative = gross
        val elapsedSample = dt.coerceIn(.008f, .065f)
        val continuous = dt <= .095f && trust >= .65f &&
            abs(step) in value*.006f..(value*.038f + elapsedSample*1.65f)
        if (!continuous || step * lastStep <= 0f) {
            flowSamples = 0
            flowTravel = 0f
            flowAge = 0f
        }
        if (continuous) {
            flowSamples++
            flowTravel += step
            flowAge += elapsedSample
        }
        lastStep = step
        val sweep = flowSamples >= 3 && flowAge >= .061f &&
            abs(flowTravel) > max(.042f, value * .102f) &&
            abs(flowTravel) > .24f * flowAge && step * deltaRatio > 0f
        if (oblique || turning || catchingUp || (sweep && abs(deltaRatio) > .18f)) {
            // A continuous lateral sweep can renew the angular hold every frame.
            // Keep observing scale during that hold, rejecting isolated crop spikes.
            val large = abs(deltaRatio) > .26f
            val stable = abs(step) < (if (large) .17f else .09f) * value
            largeDeltaFrames = if (sign != 0 && sign == scaleDirection && stable) largeDeltaFrames+1 else 0
            if ((large && largeDeltaFrames >= 4) || (!turning && largeDeltaFrames >= 5)) catchingUp = true
            if (sweep && abs(deltaRatio) > .085f) {
                scaleDirection = if (step < 0f) -1 else 1
                catchingUp = true
            }
            if (abs(deltaRatio) < (if (sweep) .012f else .048f) || deltaRatio * scaleDirection < 0f) catchingUp = false
            // Use the current measurement only for corroborated motion. Otherwise
            // a crop outlier during reacquisition must not pull the hat along.
            val goal = when {
                sweep -> gross
                scaleDirection * (previous - value) <= 0f -> value
                else -> value + scaleDirection * min(abs(previous - value), abs(gross - value))
            }
            if (!catchingUp) scaleDirection = sign
            moving = false
            trend = 0
            if (catchingUp) {
                val limit = dt.coerceIn(.01f, .065f) * .92f * trust
                value += (goal - value).coerceIn(-limit, limit)
            }
            previousBox = value * refBox / refDistance
            boxes.reset(previousBox)
            stereo.reset(value)
            return value
        }
        catchingUp = false
        largeDeltaFrames = 0
        scaleDirection = 0
        val b = boxes.median(box)
        val relative = b * refDistance / refBox
        val delta = b - previousBox
        previousBox = b
        val supported = delta * (relative - value) > 0f && abs(delta) > .004f
        if (supported) {
            trend = if (lastChange * delta > 0f) min(8, trend + 1) else 1
            lastChange = delta
        } else trend = max(0, trend - 1)
        val reliable = metric in box * .76f..box * 1.26f
        if (!reliable) {
            if (++missed == 4) stereo.reset(value)
            if (missed < 3 && trend < 2) return value
        } else missed = 0
        val target = if (reliable) stereo.median(metric) else relative
        val change = target - value
        val support = relative - value
        val onset = max(.017f, value * .038f)
        val threshold = if (moving) onset * .36f else onset
        // A background disparity on the glasses must not drag a stationary face away.
        if (reliable && calibrated && abs(change) > onset * 1.7f &&
            (support * change <= 0f || abs(support) < abs(change) * .34f)) return value
        if (!reliable && !moving && abs(change) < onset * 1.85f) return value
        quiet = if (abs(change) < threshold) quiet + 1 else 0
        if (quiet >= 2) { moving = false; return value }
        if (abs(change) < threshold) {
            moving = false
            return value
        }
        val elapsed = dt.coerceIn(.008f, .065f)
        val speed = if (reliable && !calibrated) .32f else if (reliable) 1.10f else .54f
        val k = 1f - exp(-elapsed * (if (reliable) 18f else 10f) * trust)
        val limit = speed * elapsed * trust
        value += (change * k).coerceIn(-limit, limit)
        moving = true
        if (reliable && abs(target - value) < onset) {
            calibrated = true
            refBox = b
            refDistance = target
        }
        return value
    }
}

/** Stabilise the angles before converting an eye landmark to a skull centre.
 * The same rotation must drive the lever arm, the brim and the depth proxy. */
internal class HeadAngle(private val still: Float) {
    var value = 0f; private set
    private var previous = 0f
    private var moving = false
    private var evidence = 0
    fun reset(angle: Float) { value = angle; previous = angle; moving = false; evidence = 0 }
    fun update(angle: Float, dt: Float, trust: Float) {
        if (!angle.isFinite()) return
        val diff = angle - value
        val magnitude = abs(diff)
        val sameSide = (previous - value) * diff > 0f
        val continuing = sameSide && abs(previous - value) > still
        previous = angle
        // One erroneous roll is magnified at the crown of a tall hat. A real turn
        // has a second sample in the same direction. Settle inside a smaller band.
        if (!sameSide || magnitude <= still * .52f) moving = false
        if (!moving) {
            evidence = when {
                magnitude <= still -> 0
                continuing -> evidence + 1
                else -> 1
            }
            val required = if (magnitude > still * 1.9f) 2 else 3
            if (evidence < required) return
            moving = true
        }
        val rate = (10f + 108f * (magnitude - still).coerceAtLeast(0f)).coerceAtMost(46f)
        value += diff * (1f - exp(-rate * dt.coerceIn(0f,.06f) * trust))
    }
}
