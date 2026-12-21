package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** In the launcher's local space, +Z points out of the socket. The ring is
 * 30.9 mm long and the bob centre is another 14 mm below CTRL_Chime. */
internal class BarrelBell {
    val anchor=GiftPose()
    private var valid=false
    private var px=0f;private var py=0f;private var pz=0f
    private var vx=0f;private var vy=0f;private var vz=0f
    private var cooldown=0f
    private var free=false
    var swing=0f;private set
    var inside=0f;private set
    var sideRate=0f;private set
    var inwardRate=0f;private set
    var twist=0f;private set
    var strike=0f;private set
    var stops=0;private set

    fun reset() {
        valid=false;strike=0f;free=false;cooldown=.16f
        vx=0f;vy=0f;vz=0f;sideRate=0f;inwardRate=0f
        swing=0f;inside=0f;twist=0f
    }

    fun update(base:GiftPose,dt:Float) {
        strike=0f
        anchor.set(-.0018f,-.0384f,.1184f)
        anchor.parent(base)
        val dx=anchor.x-px;val dy=anchor.y-py;val dz=anchor.z-pz
        px=anchor.x;py=anchor.y;pz=anchor.z
        if(!valid || dt !in .002f.. .055f || dx*dx+dy*dy+dz*dz>.0196f){
            reset();valid=true
            return
        }
        // A filtered change of pivot velocity excites the bob. Constant
        // velocity creates no ongoing force. Bound hand reacquisition spikes.
        val filter=1f-exp(-27f*dt)
        val ux=(dx/dt-vx)*filter;val uy=(dy/dt-vy)*filter;val uz=(dz/dt-vz)*filter
        vx+=ux;vy+=uy;vz+=uz
        val x=-ux/dt;val y=-9.81f-uy/dt;val z=-uz/dt
        val q=base
        val tx=2f*(q.qz*y-q.qy*z);val ty=2f*(q.qx*z-q.qz*x);val tz=2f*(q.qy*x-q.qx*y)
        val fx=x+q.qw*tx-q.qy*tz+q.qz*ty
        val fy=y+q.qw*ty-q.qz*tx+q.qx*tz
        val fz=z+q.qw*tz-q.qx*ty+q.qy*tx
        step(dt,fx,fy,fz)
        val r=.0449f*cos(inside)
        anchor.set(-.0018f+r*sin(swing),-.0384f-r*cos(swing),.1184f-.0449f*sin(inside))
        anchor.parent(base)
    }

    // Upper bound on the bell angle against the near guide rail and the
    // lower rounded receiver. A 13.5 mm bob contacts the guide at Z=112.5 mm.
    fun limit():Float {
        val x=.0449f*sin(swing)*cos(inside)-.0018f
        return .129f+((x-.005f)/.022f).coerceIn(0f,1f)*.29f
    }
    fun step(dt:Float,fx:Float,fy:Float,fz:Float) {
        strike=0f
        val n=ceil(dt*240f).toInt().coerceIn(1,14)
        val h=dt/n
        repeat(n) {
            cooldown-=h
            val s=sin(swing);val c=cos(swing)
            val down=(fx*s-fy*c).coerceIn(-3f,17f)
            val a=(fx*c+fy*s).coerceIn(-15f,15f)
            val b=(-fz*cos(inside)-down*sin(inside)).coerceIn(-15f,15f)
            sideRate+=(a/.0449f-4.1f*sideRate)*h
            inwardRate+=(b/.0449f-4.6f*inwardRate)*h
            swing+=h*sideRate;inside+=h*inwardRate
            if(abs(swing)>.84f) {swing=sign(swing)*.84f;sideRate*=-.32f}
            if(inside<-.77f){inside=-.77f;inwardRate=abs(inwardRate)*.34f}
            val wall=limit()
            if(inside<wall-.037f)free=true
            if(inside>=wall) {
                inside=wall
                if(inwardRate>0f){
                    val speed=inwardRate*.0449f
                    if(free && speed>.128f && cooldown<=0f){
                        strike=(.073f+.14f*(speed-.128f)).coerceAtMost(.17f)
                        stops++;cooldown=.205f
                    }
                    free=false
                    inwardRate=if(speed>.036f)-.58f*inwardRate else 0f
                    sideRate*=.97f
                }
            }
            twist+=((-sideRate*.026f).coerceIn(-.24f,.24f)-twist)*h*25f
        }
    }
}
