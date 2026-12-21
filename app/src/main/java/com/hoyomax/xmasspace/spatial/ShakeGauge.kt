package com.hoyomax.xmasspace.spatial

import kotlin.math.exp
import kotlin.math.sqrt

/** A rising or reversing hand pushes the column up. A stationary grip settles at zero. */
internal class ShakeGauge {
    var level = 0f; private set
    private var lastX=0f; private var lastY=0f; private var lastZ=0f
    private var vx=0f; private var vy=0f; private var vz=0f
    private var refX=0f; private var refY=0f; private var refZ=0f
    private var velocity=0f
    private var primed=false
    fun reset() {
        level=0f; velocity=0f; primed=false
        vx=0f; vy=0f; vz=0f
        refX=0f; refY=0f; refZ=0f
    }
    fun step(dt: Float,x: Float,y: Float,z: Float) {
        if (!x.isFinite() || !y.isFinite() || !z.isFinite()) { reset(); return }
        val dx=x-lastX; val dy=y-lastY; val dz=z-lastZ
        if (primed && dt<=0f) return
        lastX=x; lastY=y; lastZ=z
        if (!primed || dt>.065f || dx*dx+dy*dy+dz*dz>.0144f) {
            reset(); primed=true
            return
        }
        val a=1f-exp(-dt*34f)
        val b=1f-exp(-dt*7.5f)
        vx+=(dx/dt-vx)*a; vy+=(dy/dt-vy)*a; vz+=(dz/dt-vz)*a
        refX+=(vx-refX)*b; refY+=(vy-refY)*b; refZ+=(vz-refZ)*b
        val ux=vx-refX; val uy=vy-refY; val uz=vz-refZ
        val energy=sqrt(ux*ux+uy*uy+uz*uz)
        val excitation=((energy-.125f)*1.14f).coerceIn(0f,.96f)
        // Damped fluid response, substepped at any rendering cadence.
        val n=(dt*240f).toInt()+1
        val h=dt/n
        repeat(n) {
            velocity+=((excitation-level)*1150f-velocity*33f)*h
            level+=velocity*h
            if(level<=0f) { level=0f; velocity=0f }
            if(level>=1.07f) { level=1.07f; velocity=0f }
        }
        if(excitation==0f && level<.001f && velocity<=0f) { level=0f; velocity=0f }
    }
}
