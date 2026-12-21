package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.math.Quat
import kotlin.math.ceil
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt
import kotlin.math.tanh

/**
 * One instance for each hanging GLB in 01_xmas_tree/layout.json, zero-based order.
 * Attach the mesh at its authored hook on hat_root, then multiply by this local
 * rotation. The three outward stops keep the baubles on the outside of the wire.
 */
internal class OrnamentSwing {
    private class Axis {
        var previous = 0f
        var velocity = 0f
        var a = 0f
        fun seed(x: Float) {
            previous = x
            velocity = 0f
            a = 0f
        }
        fun sample(x: Float, dt: Float): Float {
            val speed = (x - previous) / dt
            val raw = ((speed - velocity) / dt).coerceIn(-28f, 28f)
            a += dt / (dt + .024f) * (raw - a)
            previous = x
            velocity = speed
            return a
        }
    }

    private val ax = Axis()
    private val ay = Axis()
    private val az = Axis()
    private var seeded = false
    private var held = false
    private var onHead = false
    private var swing = 0f
    private var rate = 0f
    private var lift = 0f
    private var liftRate = 0f

    fun reset() {
        seeded = false
        held = false
        onHead = false
        swing = 0f
        rate = 0f
        lift = 0f
        liftRate = 0f
    }

    fun step(dtSeconds: Float, x: Float, y: Float, z: Float,
             qx: Float, qy: Float, qz: Float, qw: Float,
             length: Float, index: Int, grabbed: Boolean, worn: Boolean): Quat {
        val n = qx*qx + qy*qy + qz*qz + qw*qw
        if (!n.isFinite() || n < 1e-8f || !x.isFinite() || !y.isFinite() ||
            !z.isFinite() || !length.isFinite() || !dtSeconds.isFinite()) {
            reset()
            return Quat(0f, 0f, 0f, 1f)
        }
        val k = index.coerceIn(0, 2)
        // Unit normals of the three hooks in the local horizontal plane.
        val rx = when (k) { 0 -> .469472f; 1 -> -.559193f; else -> -.961262f }
        val rz = when (k) { 0 -> .882948f; 1 -> .829038f; else -> .275637f }
        val u = x - ax.previous
        val v = y - ay.previous
        val w = z - az.previous
        if (!seeded || dtSeconds > .1f || u*u+v*v+w*w > .0484f) {
            reset()
            ax.seed(x)
            ay.seed(y)
            az.seed(z)
            seeded = true
        } else if (dtSeconds > 0f) {
            val dt = dtSeconds.coerceAtLeast(.0005f)
            val a = ax.sample(x, dt)
            val b = ay.sample(y, dt) + 9.81f
            val c = az.sample(z, dt)
            val s = 2f / n
            val fx = -a*(1f-s*(qy*qy+qz*qz)) - b*s*(qx*qy+qw*qz) - c*s*(qx*qz-qw*qy)
            val fz = -a*s*(qx*qz+qw*qy) - b*s*(qy*qz-qw*qx) - c*(1f-s*(qx*qx+qy*qy))
            val sign = if (k == 1) -1f else 1f
            val omega = sqrt(9.81f / length.coerceIn(.016f, .080f)) * (.78f + .057f*k)
            if (grabbed && !held) rate += sign * 10.6f
            if (!grabbed && held) rate -= sign * 5.8f
            if (worn && !onHead) {
                rate += sign * 8.5f
                liftRate += 5.4f
            }
            val drive = .91f * tanh((rz*fx-rx*fz)/8.6f)
            val flare = .39f * tanh((rx*fx+rz*fz)/8.6f)
            val count = ceil(dt*480f).toInt().coerceAtLeast(1)
            val h = dt/count
            repeat(count) {
                rate += h*(omega*omega*(drive-swing) - .32f*omega*rate)
                swing += h*rate
                liftRate += h*(1.32f*omega*omega*(flare-lift) - .48f*omega*liftRate)
                lift += h*liftRate
            }
        }
        held = grabbed
        onHead = worn
        val tangent = .74f*tanh(swing/.74f)
        val bias = when (k) { 0 -> .833f; 1 -> .615f; else -> 1.086f }
        val outward = bias + .137f*tanh(lift/.24f)
        val X = rx*tangent - rz*outward
        val Z = rz*tangent + rx*outward
        val angle = sqrt(X*X + Z*Z)
        val scale = sin(angle*.5f)/angle
        return Quat(X*scale, 0f, Z*scale, cos(angle*.5f))
    }
}
