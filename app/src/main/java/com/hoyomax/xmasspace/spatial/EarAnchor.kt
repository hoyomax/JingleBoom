package com.hoyomax.xmasspace.spatial

import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.hypot

/** Estimated position of the head from the visible ear(s), in the capture camera.
 * The landmark is at the middle of the pinna, not its top. Correct the eye estimate
 * only in the image plane. The ear cannot independently supply metric depth. */
internal class EarAnchor {
    var dx = 0f; private set
    var dy = 0f; private set
    var accepted = 0; private set
    private var seen = 0
    private var lastSide = 0
    private var sumX = 0f
    private var sumY = 0f

    fun reset() {
        dx = 0f; dy = 0f; seen = 0; lastSide = 0; accepted = 0
    }

    /** Use image-space order and reject the inferred far-side point in profile. */
    private fun add(u: Float, v: Float, side: Int, basis: HeadBasis,
                    eyeX: Float, eyeY: Float, distance: Float, size: Float,
                    fx: Float, fy: Float, cx: Float, cy: Float) {
        if (!u.isFinite() || !v.isFinite()) return
        if (side * basis.r02 > .30f) return
        // The far-side prediction sometimes lies on the nose. It is not an ear observation.
        if (side * ((u-cx)*distance/fx - eyeX) < .033f*size) return
        val rx = .078f * side * size
        val ry = -.018f * size
        val rz = -.088f * size
        val ex = basis.r00 * rx + basis.r01 * ry + basis.r02 * rz
        val ey = basis.r10 * rx + basis.r11 * ry + basis.r12 * rz
        val ez = basis.r20 * rx + basis.r21 * ry + basis.r22 * rz
        val earRange = distance - ez
        val x = (u - cx) * earRange / fx - ex - eyeX
        val y = (cy - v) * earRange / fy - ey - eyeY
        val residual = hypot(x, y) / size
        if (!residual.isFinite() || residual > .053f || earRange < .20f) return
        val w = ((.053f-residual) / .022f).coerceIn(0f,1f)
        sumX += x*w; sumY += y*w
        accepted = accepted or (if (side < 0) 1 else 2)
    }

    fun update(u: Float, v: Float, depth: Float, size: Float,
               fx: Float, fy: Float, cx: Float, cy: Float,
               basis: HeadBasis, lu: Float, lv: Float, ru: Float, rv: Float,
               dt: Float, trust: Float) {
        if (dt > .16f) reset()
        accepted = 0; sumX = 0f; sumY = 0f
        val eyeX = (u - cx) * depth / fx
        val eyeY = (cy - v) * depth / fy
        if (trust > .6f && depth.isFinite() && depth > .2f && size in .75f..1.4f) {
            val leftFirst = if (lu.isFinite() && ru.isFinite()) lu <= ru else
                if (lu.isFinite()) lu < u else ru > u
            val side = if (leftFirst) -1 else 1
            add(lu,lv,side,basis,eyeX,eyeY,depth,size,fx,fy,cx,cy)
            add(ru,rv,-side,basis,eyeX,eyeY,depth,size,fx,fy,cx,cy)
        }
        seen = if (accepted == 0) 0 else if (accepted == lastSide) minOf(3,seen+1) else 1
        lastSide = accepted
        val weight = when {
            seen < 2 -> 0f
            accepted == 3 -> .34f // the sum contains both sides
            else -> .32f + .28f * abs(basis.r02)
        }
        val limit = .014f * size.coerceIn(.75f,1.4f)
        val k = 1f - exp(-dt.coerceIn(0f,.06f) * (if (weight > 0f) 16f else 10f))
        val cap = dt.coerceIn(0f,.06f) * .105f
        dx += (((sumX*weight).coerceIn(-limit,limit)-dx)*k).coerceIn(-cap,cap)
        dy += (((sumY*weight).coerceIn(-limit,limit)-dy)*k).coerceIn(-cap,cap)
    }
}
