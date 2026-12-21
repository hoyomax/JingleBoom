package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Transform
import com.pico.spatial.core.math.Vector3
import kotlin.math.ceil
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt
import kotlin.math.tanh

/**
 * One per slot, exclusively for 08_gift_box. Call step once per scene update using
 * the visual root in stage space, then apply for every canonical bone, including
 * zero-delta bones. Reset on slot reuse. This class never writes ECS components.
 */
internal class GiftSpring {
    private class Axis(hz: Float, damping: Float, private val gain: Float, private val limit: Float) {
        private val omega = hz * 6.2831853f
        private val drag = 2f * damping * omega
        private var last = 0f
        private var velocity = 0f
        var acceleration = 0f
            private set
        var speed = 0f
        private var displacement = 0f

        fun clear(sample: Float) {
            last = sample
            velocity = 0f
            acceleration = 0f
            speed = 0f
            displacement = 0f
        }

        fun sample(position: Float, dt: Float) {
            val next = (position - last) / dt
            val a = ((next - velocity) / dt).coerceIn(-26f, 26f)
            acceleration += dt / (dt + .051f) * (a - acceleration)
            velocity = next
            last = position
        }

        fun solve(force: Float, steps: Int, h: Float, span: Float, down: Float = span): Float {
            // Bound the excitation before integrating. Large head rotations used to
            // leave the tip pinned at full bend until the next change of direction.
            val drive = gain * limit * tanh(force / limit)
            repeat(steps) {
                val restore = omega * omega * displacement * (1f + 680f * displacement * displacement)
                speed += h * (drive - drag * speed - restore)
                displacement += h * speed
            }
            val travel = if (displacement > 0f) span else down
            return if (span == 0f) displacement else travel * tanh(displacement / travel)
        }
    }

    private val lateral = Axis(2.17f, .092f, .91f, 2.2f)
    private val vertical = Axis(2.73f, .115f, .86f, 4.5f)
    private val depth = Axis(2.14f, .13f, .72f, 2.2f)
    private var seeded = false
    private var lastWorn = false
    private var lastX = 0f
    private var lastY = 0f
    private var lastZ = 0f
    private val positions = FloatArray(9)
    private val turns = FloatArray(12)
    private var solved = false

    fun reset() {
        seeded = false
        lastWorn = false
        lateral.clear(0f)
        vertical.clear(0f)
        depth.clear(0f)
        solved = false
    }

    fun step(dtSeconds: Float, x: Float, y: Float, z: Float,
             qx: Float, qy: Float, qz: Float, qw: Float, worn: Boolean) {
        val norm2 = qx*qx + qy*qy + qz*qz + qw*qw
        if (!norm2.isFinite() || norm2 < 1e-8f || !x.isFinite() || !y.isFinite() ||
            !z.isFinite() || !dtSeconds.isFinite()) {
            reset()
            return
        }
        if (dtSeconds <= 0f) return
        val dt = dtSeconds.coerceAtLeast(.0005f)
        val s = 2f / norm2
        val xx = 1f-s*(qy*qy+qz*qz)
        val xy = s*(qx*qy-qw*qz)
        val xz = s*(qx*qz+qw*qy)
        val yx = s*(qx*qy+qw*qz)
        val yy = 1f-s*(qx*qx+qz*qz)
        val yz = s*(qy*qz-qw*qx)
        val zx = s*(qx*qz-qw*qy)
        val zy = s*(qy*qz+qw*qx)
        val zz = 1f-s*(qx*qx+qy*qy)
        // A rotating hat moves the spring tip even if its brim is stationary.
        val px = x + .23f*xy
        val py = y + .23f*yy
        val pz = z + .23f*zy
        val u = px-lastX
        val v = py-lastY
        val w = pz-lastZ
        lastX = px
        lastY = py
        lastZ = pz
        if (!seeded || dt > .10f || u*u+v*v+w*w > .0484f) {
            reset()
            lateral.clear(px)
            vertical.clear(py)
            depth.clear(pz)
            seeded = true
            lastWorn = worn
            return
        }
        lateral.sample(px,dt)
        vertical.sample(py,dt)
        depth.sample(pz,dt)
        val ax = lateral.acceleration
        val ay = vertical.acceleration + 1.35f
        val az = depth.acceleration
        if (worn && !lastWorn) vertical.speed -= .245f
        lastWorn = worn
        val steps = ceil(dt*480f).toInt().coerceAtLeast(1)
        val h = dt / steps
        val xDrive = lateral.solve(-xx*ax-yx*ay-zx*az, steps, h, 0f)
        val yDrive = vertical.solve(1.35f-xy*ax-yy*ay-zy*az, steps, h, .034f, .0155f)
        val zDrive = depth.solve(-xz*ax-yz*ay-zz*az, steps, h, 0f)
        val xRot = 15f*zDrive
        val zRot = -26f*xDrive
        val magnitude = sqrt(xRot*xRot + zRot*zRot)
        val rx = if (magnitude < 1e-8f) 0f else xRot/magnitude
        val rz = if (magnitude < 1e-8f) 1f else zRot/magnitude
        val angle = .798f*tanh(magnitude/.798f)
        // The foot stays vertical. Integrate the centreline at each arc midpoint.
        var height = .15101254f
        for (k in 0..2) {
            val mid = angle*midpoint[k]
            height += length[k]*cos(mid) - .004f*rz*sin(mid)
        }
        // Actual tilted lower rim of the lid, with > 8 mm safety margin.
        val rowX = rz*sin(angle)
        val rowY = cos(angle)
        val rowZ = -rx*sin(angle)
        var floor = 1f
        for (i in 0..6) {
            val j = 3*i
            floor = min(floor,low[j]*rowX + low[j+1]*rowY + low[j+2]*rowZ)
        }
        val gap = .178f - floor - height - yDrive
        val extension = yDrive + .5f*(gap + sqrt(gap*gap + .000016f))
        for (k in 0..2) {
            val prev = angle*phase[k]
            val half = angle*(phase[k+1]-phase[k])*.5f
            val a = sin(half)
            val b = cos(half)-1f
            val stretch = lift[k]*extension
            // R(-previous) times the bent segment, minus the rest offset.
            val x = -.004f*rz*rz*b-rz*length[k]*a+rz*sin(prev)*stretch
            val y = length[k]*b-.004f*rz*a+cos(prev)*stretch
            val z = .004f*rx*rz*b+rx*length[k]*a-rx*sin(prev)*stretch
            toRest(k,positions,k*3,x,y,z)
            toRest(k+1,turns,k*4,a*rx,0f,a*rz)
            turns[k*4+3] = b+1f
        }
        solved = true
    }

    // Inverse global bind orientations for crown_01..tail_01.
    private fun toRest(k: Int, out: FloatArray, j: Int, x: Float, y: Float, z: Float) {
        when (k) {
            1 -> {
                out[j] = .97687861f*x+.15028907f*y-.15205723f*z
                out[j+1] = -.15205724f*x+.98837165f*y
                out[j+2] = .15028907f*x+.02312140f*y+.98837171f*z
            }
            2 -> {
                out[j] = .98904111f*x+.10410958f*y-.10468477f*z
                out[j+1] = -.10468477f*x+.99450544f*y
                out[j+2] = .10410957f*x+.01095890f*y+.99450544f*z
            }
            else -> {
                out[j] = x
                out[j+1] = y
                out[j+2] = z
            }
        }
    }

    fun apply(bone: Int, rest: Transform, simulated: Transform): Transform {
        if (bone !in 0..11) return simulated
        val p = rest.position
        if (bone == 11 && p.y > .010f) {
            return Transform(Vector3(p.x+.0047f, p.y-.0226f, p.z+.0004f), rest.quaternion, rest.scale)
        }
        if (bone !in 6..8 || !solved) return rest
        val i = (bone-6)*3
        val j = (bone-6)*4
        val pos = Vector3(p.x+positions[i],p.y+positions[i+1],p.z+positions[i+2])
        val x = turns[j]
        val y = turns[j+1]
        val z = turns[j+2]
        val w = turns[j+3]
        val r = rest.quaternion
        return Transform(pos, Quat(
            r.w*x+r.x*w+r.y*z-r.z*y,
            r.w*y+r.y*w+r.z*x-r.x*z,
            r.w*z+r.z*w+r.x*y-r.y*x,
            r.w*w-r.x*x-r.y*y-r.z*z
        ), rest.scale)
    }

    private companion object {
        val phase = floatArrayOf(0f,.185f,.555f,1f)
        val midpoint = floatArrayOf(.0925f,.370f,.7775f)
        val length = floatArrayOf(.024f,.026f,.038f)
        val lift = floatArrayOf(.17f,.35f,.48f)
        val low = floatArrayOf(
            -.11694f,-.02443f,-.07797f, .11037f,.01211f,.06869f,
            -.06907f,-.04164f,.10831f, .06336f,.02677f,-.11828f,
            -.0944f,-.03459f,-.00214f, -.11423f,-.02711f,-.07777f,
            -.09116f,-.03645f,.03093f
        )
    }
}
