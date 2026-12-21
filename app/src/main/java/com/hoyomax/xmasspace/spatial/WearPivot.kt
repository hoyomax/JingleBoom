package com.hoyomax.xmasspace.spatial

import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.hypot

/** One world-space brim centre per wearer. A change of angle alone cannot lift it. */
internal class WearPivot {
    var y = 0f; private set
    var turning = false; private set
    var pinXZ = false; private set
    var rising = false; private set
    private var reference = 0f
    private var turnYaw = 0f
    private var holdUntil = 0L
    private var votes = 0
    private var travel = 0
    private var translating = false
    private var settled = 0
    private var last = 0L
    private var raw = 0f
    private var rawFace = 0f
    private var consistent = 0
    private var largeTravel = false
    private var yBefore = 0f
    private var transition = 0L
    // Render between measured heights, never extrapolate vertical velocity.
    fun displayHeight(now: Long): Float {
        if (transition == 0L || yBefore == y) return y
        val k = ((now-transition)*1e-9f/.034f).coerceIn(0f,1f)
        return yBefore + (y-yBefore)*k
    }
    fun commit(now: Long) {
        yBefore = displayHeight(now)
        transition = now
    }
    private var box0 = 0f
    private var span0 = 0f
    private var depth0 = 0f
    private var direction = 0
    private var evidence = 0
    private var expiry = 0L
    var travelling = false; private set

    // Run before the still-frame shortcut. A face can become perfectly still again
    // while the ordinary depth filter is still catching up to a walk.
    private val crop = ThreeSamples()
    private var stableGoal = 0f
    private var lastBox = 0f
    private var lastObservation = 0L
    private var farSince = 0L
    private var farSign = 0
    private var supported = 0
    var recovering = false; private set

    fun recoverRange(time: Long, depth: Float, box: Float, span: Float, stereo: Float,
                     valid: Boolean): Float {
        val gap = time - lastObservation
        if (!valid || gap !in 1..210_000_000L || box <= 0f || depth <= 0f || box0 <= 0f) {
            farSign = 0
            supported = 0
            recovering = false
            lastBox = 0f
            if (!valid || box <= 0f || depth <= 0f || box0 <= 0f) return depth
        }
        lastObservation = time
        if (lastBox == 0f) crop.reset(box)
        val observed = crop.median(box)
        val jump = lastBox > 0f && abs(observed/lastBox-1f) > .26f
        val dt = (gap*1e-9f).coerceIn(.008f,.067f)
        // A few pixels of quantisation matter at range. Exit recovery near
        // the centre of a stable cluster, rather than its nearest edge.
        val target = observed * (depth0 / box0).coerceIn(.91f,1.09f)
        if (lastBox == 0f || jump || abs(target-stableGoal) > .13f*target) stableGoal = target
        else stableGoal += (target-stableGoal)*(1f-exp(-9f*dt))
        val goal = if (recovering) stableGoal else target
        val ratio = goal / depth
        val sign = if (ratio > 1f) 1 else -1
        val change = abs(ratio-1f)
        lastBox = observed
        val onset = if (farSign == sign) .095f else .155f
        if (jump || farSign != sign || change < (if (recovering) .012f else onset)) {
            farSince = time
            supported = 0
            recovering = false
            farSign = if (change < onset) 0 else sign
            if (farSign == 0) return depth
        }
        // Compare independent cues in ratios, so an 8% discrepancy at 3 m
        // still agrees just as well as an 8% discrepancy at arm's length.
        val landmarks = if (span > 0f && span0 > 0f) span0 * depth0 / span else 0f
        fun agrees(d: Float) = d > 0f && abs(d/goal-1f) < .22f && sign*(d/depth-1f) > .085f
        val proof = agrees(landmarks) || agrees(stereo)
        supported = if (proof) minOf(4,supported+1) else 0
        val wait = when {
            supported >= 3 -> 75_000_000L
            landmarks == 0f && stereo == 0f -> 480_000_000L
            else -> 1_000_000_000L
        }
        if (!recovering && time-farSince < wait) return depth
        recovering = true
        val step = (goal-depth)*(1f-exp(-14f*dt))
        val limit = dt * (if (change > .35f) 2.65f else 1.55f)
        return depth + step.coerceIn(-limit,limit)
    }

    fun resetRange(box: Float, span: Float, depth: Float) {
        lastObservation = 0L
        lastBox = 0f
        farSign = 0
        recovering = false
        supported = 0
        box0 = box
        span0 = span
        depth0 = depth
        evidence = 0
        direction = 0
        travelling = false
        expiry = 0L
    }

    // A changing crop alone (profile, hand over cheek, sunglasses) cannot move the
    // wearer in depth. Use the vertical eye-to-mouth distance or measured stereo.
    fun allowRange(time: Long, depth: Float, box: Float, span: Float, stereo: Float,
                   occlusion: Boolean): Boolean {
        if (time > expiry || occlusion) {
            evidence = 0
            travelling = false
        }
        expiry = time + 145_000_000L
        if (occlusion || box0 <= 0f || depth <= 0f) return false
        if (span0 <= 0f && span > 0f) span0 = span * depth / depth0
        val ratio = box * depth0 / (box0 * depth)
        val sign = if (ratio > 1f) 1 else -1
        val scaled = if (span > 0f) span0 * depth0 / (span * depth) else 1f
        val stereoOK = stereo > 0f && abs(stereo/depth-ratio) < .12f &&
            sign*(stereo/depth-1f) > .060f
        val landmarkOK = sign*(scaled-1f) > .072f && abs(scaled-ratio) <= .17f
        val distance = abs(ratio - 1f)
        if (travelling && (distance < .042f || sign != direction)) {
            travelling = false
            evidence = 0
        }
        if (travelling && (landmarkOK || stereoOK || distance < .11f)) return true
        travelling = false
        if (sign != direction) evidence = 0
        direction = sign
        if (distance < (if (turning) .158f else .103f) || !(landmarkOK || stereoOK)) {
            evidence = 0
            return false
        }
        evidence++
        travelling = evidence >= when {
            stereoOK -> 3
            turning -> 7
            else -> 4
        }
        return travelling
    }

    fun reset(time: Long, height: Float, faceY: Float, yaw: Float) {
        y = height
        reference = faceY
        raw = height
        rawFace = faceY
        transition = 0L
        yBefore = height
        consistent = 0
        largeTravel = false
        turnYaw = yaw
        last = time
        holdUntil = 0L
        votes = 0
        travel = 0
        translating = false
        settled = 0
        turning = false
        pinXZ = false
        rising = false
    }

    fun observeYaw(time: Long, yaw: Float) {
        if (abs(yaw - turnYaw) > .070f) {
            turnYaw = yaw
            holdUntil = time + 370_000_000L
        }
        turning = time < holdUntil
    }

    fun update(time: Long, height: Float, faceY: Float, dx: Float, dz: Float, rangeStep: Float = 0f) {
        if (time <= last || !height.isFinite() || !faceY.isFinite()) return
        val dt = ((time - last) * 1e-9f).coerceIn(.005f,.067f)
        last = time
        // Let a walk or lean break the horizontal pivot without waiting for the turn to end.
        val distance = hypot(dx,dz)
        travel = if (turning && distance > .037f) minOf(3,travel+1) else 0
        settled = if (distance < .012f) minOf(3,settled+1) else 0
        if (travel >= 2 || distance >= .080f) translating = true
        if (settled == 3) translating = false
        pinXZ = turning && !translating && rangeStep == 0f

        // Two independent observations must agree on the direction of travel.
        // Face box centre is unaffected by the rotation of the eye-to-brim lever.
        val error = height - y
        val direction = if (error < 0f) -1 else 1
        val support = (faceY - reference) * direction
        val step = (height-raw)*direction
        val faceStep = (faceY-rawFace)*direction
        val coherent = step in .003f..dt*.95f && faceStep in .002f..dt*1.1f
        raw = height
        rawFace = faceY
        consistent = if (coherent) minOf(4,consistent+1) else 0
        val threshold = if (turning) .040f else .022f
        val corroborated = abs(error) > threshold && support > threshold*.67f
        votes = when {
            !corroborated -> 0
            votes*direction <= 0 -> direction
            else -> (votes+direction).coerceIn(-4,4)
        }
        if (abs(votes) >= (if (turning && abs(error)<.075f) 3 else 2) ||
            (consistent >= 3 && abs(error) > .024f && support > .022f)) rising = true
        if (!rising) return
        // A seated/standing transition moves both centres by a substantial
        // fraction of a head. Only accelerate after two concordant samples.
        if (abs(error) >= .095f && support >= .065f && votes*direction >= 2) largeTravel = true
        if (support < 0f || abs(error) < .022f) largeTravel = false
        if (abs(error) < .005f || (support < -.01f && abs(error) < threshold)) {
            rising = false
            votes = 0
            reference = faceY
            return
        }
        // Do not pay back a dead band's accumulated error in a single display frame.
        val sustained = consistent >= 3
        val rate = if (largeTravel) 38f else if (sustained) 28f else 11f
        val limit = if (largeTravel) minOf(.108f,dt*2.15f)
                    else if (rangeStep != 0f) minOf(.050f, .010f + abs(rangeStep)*.62f)
                    else if (sustained) minOf(.017f,dt*.60f) else minOf(.010f,dt*.27f)
        val dy = (error*(1f-exp(-rate*dt))).coerceIn(-limit,limit)
        y += dy
        reference += dy
    }
}
