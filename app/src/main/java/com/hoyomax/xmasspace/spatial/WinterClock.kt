package com.hoyomax.xmasspace.spatial

/** Translate *transitions* from the native pool into clip time. No time advances during a Stage pause. */
internal class WinterClock {
    var id = 0; private set
    var state = SimFrame.HAT_HIDDEN; private set
    var frame = 0f; private set
    var previousFrame = -1f; private set
    var seconds = 0f; private set
    var dt = 0f; private set
    var started = false; private set
    private var lastTime = -1f
    private val shake = ShakeGauge()
    private var warmedSeconds = 0f
    private var seated = false

    /** Apply fit corrections before the last airborne frame (shortest flight is 0.46 s). */
    val fitBlend: Float get() {
        if (state==SimFrame.HAT_WORN) return 1f
        if (state!=SimFrame.HAT_FLYING) return 0f
        val u=((seconds-.14f)/.27f).coerceIn(0f,1f)
        return u*u*(3f-2f*u)
    }

    /** Use the two-finger midpoint so pendulum motion alone cannot heat the hat. */
    fun handSample(valid: Boolean, x: Float, y: Float, z: Float) {
        if (!valid || id!=6 || state!=SimFrame.HAT_HELD) { shake.reset(); return }
        shake.step(if(started) 0f else dt,x,y,z)
    }

    val temperature: Float get() {
        if (id==6 && state==SimFrame.HAT_HELD) return shake.level
        if (id != 6 || state != SimFrame.HAT_WORN) return 0f
        val u = (warmedSeconds / 3f).coerceIn(0f,1f)
        return u*u*(3f-2f*u)
    }

    fun tick(next: Int, phase: Int, now: Float, onHead: Boolean = phase==SimFrame.HAT_WORN) {
        dt = if (lastTime < 0f || now < lastTime) 0f else (now - lastTime).coerceAtMost(.1f)
        lastTime = now
        started = next != id || phase != state
        seconds = if (started) 0f else seconds + dt
        // A gaze throw can rest at an empty spatial anchor before a wearer appears.
        if (started || next!=6 || phase!=SimFrame.HAT_WORN) {
            warmedSeconds=0f
            seated=false
        }
        if (next==6 && phase==SimFrame.HAT_WORN && onHead) {
            if (seated) warmedSeconds=(warmedSeconds+dt).coerceAtMost(3f)
            seated=true
        }
        previousFrame = frame
        id = next
        state = phase
        frame = when (state) {
            SimFrame.HAT_HELD -> (46f + seconds*90f).coerceAtMost(130f)
            SimFrame.HAT_FLYING -> (131f + seconds*90f).coerceAtMost(180f)
            SimFrame.HAT_WORN -> (181f + seconds*90f).coerceAtMost(539f)
            else -> 0f
        }
        if (started) { previousFrame = frame - 1f; shake.reset() }
    }

    fun crosses(videoFrame: Int) = previousFrame < videoFrame * 3 && frame >= videoFrame * 3
    fun lightLevel(now: Float, index: Int, count: Int): Float {
        if (count < 1) return 0f
        // Two chases share a wire, so the near side no longer goes dark for a whole turn.
        val half = count * .5f
        var phase = ((now % 2.8f) * count / 2.8f - index + count) % half
        // Odd counts place the second crest halfway between adjacent bulbs.
        // Start the attack early enough for both neighbours to catch that crest.
        val rise = 1.55f
        if (phase > half - rise) phase -= half
        val u = (if (phase < 0f) 1f + phase / rise else 1f - phase / 3.5f).coerceIn(0f, 1f)
        return (.045f + .955f * u * u * (3f - 2f * u)).coerceIn(.045f, 1f)
    }
}
