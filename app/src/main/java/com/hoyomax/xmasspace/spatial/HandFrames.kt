package com.hoyomax.xmasspace.spatial

import kotlin.math.abs

/**
 * Thread-safe off-thread callback buffer for PICO HandTrackingProvider.
 * Smooths arrival jitter, detects pauses/interruptions, and guards provider restarts.
 */
internal class HandFrames<T : Any> {
    private val queue = arrayOfNulls<Any>(6)
    private val stamps = LongArray(6)
    private val batch = arrayOfNulls<Any>(6)
    private val times = LongArray(6)
    private val gaps = FloatArray(6)

    private var period = 0L
    private var previousInterval = 0L
    private var cadence = 0L
    private val arrivals = LongArray(5)
    private var samples = 0
    private var span4 = 0L
    private var rhythm = 0L
    private var measured = 0L

    private var head = 0
    private var size = 0
    private var lastPacket = 0L
    private var last: T? = null
    private var lastRead = 0L
    private var restartAt = 0L
    private var restarts = 0
    private var suspended = false
    private var lag = 0L
    private var correction = 0f

    var count = 0
        private set
    var interrupted = false
        private set
    var stale = false
        private set
    var deferred = false
        private set
    var newest: T? = null
        private set

    private fun sampleTime(t: Long): Long {
        if (samples == 0 || samples >= Int.MAX_VALUE - 5 || t - lastPacket > 90_000_000L ||
            (period > 0L && (t - lastPacket > period * 5 / 2 ||
                (previousInterval > period * 17 / 10 && t - lastPacket > period * 3 / 4)))
        ) {
            samples = 0
            span4 = 0L
            rhythm = 0L
            measured = 0L
        }
        arrivals[samples % 5] = t
        samples++
        if (samples < 5) return t
        val p = (t - arrivals[samples % 5]) / 4
        val stable = p in 6_000_000L..36_000_000L && abs(p - span4) < 450_000L
        if (stable) rhythm = p
        span4 = p
        if (rhythm == 0L) return t
        if (!stable && t - lastPacket < rhythm * 16 / 10) return t
        var at = t
        for (j in 1..4) at = minOf(at, arrivals[(samples + 4 - j) % 5] + rhythm * j)
        if (t - at >= rhythm - 120_000L || at <= measured || t - lastPacket >= 2 * rhythm) {
            rhythm = 0L
            return t
        }
        return at
    }

    @Synchronized
    fun suspendInput() {
        suspended = true
        size = 0
        last = null
        newest = null
        lastPacket = 0L
        lag = 0L
        restartAt = 0L
        restarts = 0
    }

    @Synchronized
    fun offer(value: T, now: Long) {
        if (suspended || value === last) return
        last = value
        queue[head] = value
        stamps[head] = now
        head = (head + 1) % queue.size
        if (size < queue.size) size++
    }

    @Suppress("UNCHECKED_CAST")
    fun sample(i: Int): T = batch[i] as T

    fun age(i: Int): Float = (times[count - 1] - times[i]) * 1e-9f

    fun sensorSpan(displayDt: Float): Float {
        val span = displayDt + correction
        return if (span in 0.0001f..0.18f) span else displayDt
    }

    fun gapBefore(i: Int): Float = gaps[i]

    @Synchronized
    fun drain(now: Long, active: Boolean) {
        count = 0
        interrupted = suspended || (lastRead != 0L && now - lastRead > 380_000_000L)
        suspended = false
        val previousRead = lastRead
        lastRead = now
        if (!active || interrupted) {
            newest = null
            period = 0
            previousInterval = 0
            cadence = 0
            samples = 0
            measured = 0
        }
        for (k in size downTo 1) {
            val i = (head + queue.size - k) % queue.size
            if (!active || now - stamps[i] > 90_000_000L) continue
            val previous = measured
            val stamp = sampleTime(stamps[i])
            val interval = stamp - previous
            cadence = if (interval in 6_000_000L..40_000_000L &&
                abs(interval - previousInterval) < 500_000L
            ) interval else 0L
            previousInterval = interval
            gaps[count] = if (previous > 0 && period > 0 && interval > period * 17 / 10 && interval <= 120_000_000L) {
                period * 1e-9f
            } else {
                0f
            }
            if (interval in 6_000_000L..40_000_000L) {
                period = if (period == 0L) interval else (period * 3 + interval.coerceIn(period * 3 / 4, period * 5 / 4)) / 4
            }
            lastPacket = stamps[i]
            batch[count] = queue[i]
            measured = stamp
            times[count++] = measured
        }
        val elapsed = (now - measured).coerceAtLeast(0L)
        val blank = active && !interrupted && count == 0 && newest != null
        val step = if (cadence > 0) cadence else period
        val delay = when {
            count > 0 || (blank && elapsed < 24_000_000L) -> elapsed
            !active || interrupted -> 0L
            blank && step > 0 && elapsed in step..90_000_000L -> elapsed % step + step
            blank && step == 0L -> 0L
            else -> lag
        }
        deferred = blank && now - previousRead + lag - delay <= 100_000L
        stale = blank && !deferred && now - lastPacket >= maxOf(35_000_000L, step * 8 / 5)
        val nextLag = if (deferred) now - previousRead + lag else delay
        correction = if (!active || interrupted) 0f else (lag - nextLag) * 1e-9f
        lag = nextLag
        size = 0
        if (count > 0) {
            newest = sample(count - 1)
            restartAt = 0L
            restarts = 0
        } else if (now - lastPacket > 110_000_000L) {
            newest = null
        }
    }

    fun needsRestart(now: Long, expected: Boolean): Boolean {
        if (!expected || newest != null) {
            restartAt = 0
            restarts = 0
            return false
        }
        if (restartAt == 0L) restartAt = now + 700_000_000L
        if (now < restartAt || restarts >= 3) return false
        restarts++
        restartAt = now + 3_000_000_000L
        return true
    }
}

/**
 * Filters out a frozen hand skeleton (e.g., when the player switches one hand to a controller).
 */
internal class HandFreshness {
    private val previous = FloatArray(SimFrame.HAND_STRIDE)
    private var lastChange = 0L
    var frozen = false
        private set

    fun reset() {
        previous.fill(0f)
        lastChange = 0L
        frozen = false
    }

    fun filter(buffer: FloatArray, offset: Int, now: Long) {
        if (buffer[offset] <= 0f) return
        var changed = lastChange == 0L
        for (j in 1 until SimFrame.HAND_STRIDE) {
            val v = buffer[offset + j]
            if (!v.isFinite()) {
                buffer[offset] = 0f
                return
            }
            val limit = when (j) {
                in 1..9, in 30..35 -> 0.00065f
                in 10..13 -> 0.00035f
                else -> 0.00006f
            }
            if (abs(v - previous[j]) > limit) changed = true
        }
        if (changed) {
            buffer.copyInto(previous, 1, offset + 1, offset + SimFrame.HAND_STRIDE)
            lastChange = now
        }
        frozen = now - lastChange >= 410_000_000L
        if (frozen) buffer[offset] = 0f
    }
}

/** Input slots are overwritten for launching and hidden during the simulation.
 * Cache only BEFORE routing and freshness checks. Every new provider sample,
 * recenter, interruption or tracking timeout invalidates the cached joints. */
internal class StageHands {
    private val packed=FloatArray(2*SimFrame.HAND_STRIDE)
    private var cached=false
    fun restore(input:FloatArray,reusable:Boolean):Boolean {
        if(!reusable || !cached){cached=false;return false}
        packed.copyInto(input)
        return true
    }
    fun save(input:FloatArray) {
        input.copyInto(packed,endIndex=packed.size)
        cached=true
    }
}
