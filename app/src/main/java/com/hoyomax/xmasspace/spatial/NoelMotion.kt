package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** The rig stays upright in stage space. Only its inner drum spins. */
internal class NoelMotion {
    companion object {
        const val DESCENT=2.48f
        const val PIN_X=.34531f
        const val PIN_Y=-.45308f
        const val PIN_Z=.26575f
    }
    val wheel=NoelWheel()
    val pose=GiftPose()
    private val origin=GiftPose()
    private var facing=0f
    private var delivered=-1
    private val receive=GiftPose()
    private val grip=GiftPose()
    private val local=GiftPose()
    private val left=StartSnap()
    private val right=StartSnap()
    private var positioned=false
    var time=-1f;private set
    val started get()=time>=0f
    // The last part of the brake is already within hand reach. Let the
    // player engage the displayed surface before the final hover settles.
    val ready get()=time>=DESCENT-.32f
    var moving=false;private set
    var tiltX=0f;private set
    var tiltZ=0f;private set
    private var springX=0f
    private var springZ=0f
    private var returnAge=1f
    private val fingers=NoelFingers()
    private var pinch=false
    private var winding=false
    private var armed=false
    fun start() {if(!started)time=0f}
    fun skip() {if(!started)time=DESCENT}
    fun begin(input:FloatArray,dt:Float,viewer:GiftPose,reset:Boolean) {
        if(!started) {
            if(!left.step(input,0,dt) && !right.step(input,SimFrame.IN_RIGHT_HAND,dt))return
            time=0f
        }
        facing=2f*atan2(viewer.qy,viewer.qw)
        if(!positioned || reset) {
            origin.set(-.412f,-.314f,-.992f,0f,sin(.226f),0f,cos(.226f))
            origin.parent(viewer)
            positioned=true
            moving=false;winding=false;pinch=false;armed=false
            springX=0f;springZ=0f;tiltX=0f;tiltZ=0f
            if(reset)wheel.consume()
        }
        time+=dt
        val t=(time/DESCENT).coerceAtMost(1f)
        val height=2.75f*(1f-t)*(1f-t)*(1f+.75f*t)
        val bob=.012f*sin(time*2.24f)*NoelWheel.ease(returnAge/.46f)
        pose.set(origin.x,origin.y+height+bob,origin.z,0f,origin.qy,0f,origin.qw)
    }
    fun drive(input:FloatArray,dt:Float,enabled:Boolean):Boolean {
        if(!ready)return false
        val w=wheel
        // Use live yaw for the handoff even if the stationary machine stays anchored.
        if(input[SimFrame.IN_FWD_X].isFinite() && input[SimFrame.IN_FWD_Z].isFinite() &&
            hypot(input[SimFrame.IN_FWD_X],input[SimFrame.IN_FWD_Z])>.2f)
            facing=atan2(-input[SimFrame.IN_FWD_X],-input[SimFrame.IN_FWD_Z])
        val valid=enabled && input[0]>.5f && input[SimFrame.IN_INTERRUPTED]<.5f
        val c=1-2*pose.qy*pose.qy;val s=2*pose.qy*pose.qw
        fun place(x:Float,y:Float,z:Float) {
            val a=x-pose.x;val b=z-pose.z
            local.set(c*a-s*b,y-pose.y,s*a+c*b)
        }
        val dx=input[1]-input[4];val dy=input[2]-input[5];val dz=input[3]-input[6]
        val gap=sqrt(dx*dx+dy*dy+dz*dz)
        val prior=pinch
        pinch=valid && gap < if(prior).037f else .022f
        val x=(input[1]+input[4])*.5f;val y=(input[2]+input[5])*.5f;val z=(input[3]+input[6])*.5f
        val begin=armed && pinch && !prior
        armed=valid && !pinch
        place(x,y,z)
        if(begin) {
            val ax=abs(local.x)-PIN_X;val az=abs(local.z)-PIN_Z
            if(ax*ax+az*az<.097f*.097f && abs(local.y-PIN_Y)<.181f) {
                moving=true;grip.set(x-pose.x,y-pose.y,z-pose.z)
            } else {
                val a=-4f*w.phase*NoelWheel.STEP
                val hy=.139734f*cos(a)-.125202f*sin(a)
                val hz=.139734f*sin(a)+.125202f*cos(a)
                if(!w.busy && abs(local.x+.4276f)<.119f && hypot(local.y-hy,local.z-hz)<.087f)
                    winding=true
            }
        }
        var tx=0f;var tz=0f
        val capture=moving || winding
        if(moving) {
            if(pinch) {
                val nx=x-grip.x;val ny=y-grip.y;val nz=z-grip.z
                val vx=(nx-pose.x)/dt; val vz=(nz-pose.z)/dt
                tx=((s*vx+c*vz)*.26f).coerceIn(-.31f,.31f)
                tz=(-(c*vx-s*vz)*.26f).coerceIn(-.31f,.31f)
                origin.set(nx,ny,nz,0f,pose.qy,0f,pose.qw)
                pose.set(nx,ny,nz,0f,pose.qy,0f,pose.qw)
                returnAge=0f
            } else moving=false
        } else returnAge+=dt
        // Analytic damped spring, including the brief counter-swing after braking.
        if(tx!=0f || tz!=0f || tiltX!=0f || tiltZ!=0f || springX!=0f || springZ!=0f) {
            val decay=exp(-12f*dt)
            val cs=decay*cos(16f*dt)
            val sn=decay*sin(16f*dt)/16f
            val x0=tiltX-tx;val z0=tiltZ-tz
            tiltX=tx+x0*(cs+12f*sn)+springX*sn
            tiltZ=tz+z0*(cs+12f*sn)+springZ*sn
            springX=springX*(cs-12f*sn)-400f*sn*x0
            springZ=springZ*(cs-12f*sn)-400f*sn*z0
            val angle=hypot(tiltX,tiltZ)
            if(angle>.38f){tiltX*=.38f/angle;tiltZ*=.38f/angle}
            if(angle+abs(springX)+abs(springZ)<.0004f && tx==0f && tz==0f){
                tiltX=0f;tiltZ=0f;springX=0f;springZ=0f
            }
        }
        if(winding) {
            if(pinch)w.wind(atan2(local.z,local.y))
            else {winding=false;if(valid)w.releaseCrank() else w.cancelCrank()}
        } else {
            val tracked=valid && !pinch && !capture
            val count=fingers.sample(input,tracked)
            val tip=fingers.tip
            place(input[tip],input[tip+1],input[tip+2])
            w.touch(dt,local.x,local.y,local.z,tracked,count)
        }
        // Hit test the exact phase on screen before advancing inertia.
        w.tick(dt)
        return capture || w.mode==NoelWheel.Mode.DRAG
    }
    fun delivery(out:GiftPose,eye:GiftPose,width:Float) {
        val track=wheel.track
        val frame=(wheel.age*30f).coerceIn(0f,(track.size/8-1).toFloat())
        val i=frame.toInt()*8
        val j=min(i+8,track.size-8)
        val u=frame-i/8
        fun value(c:Int)=track[i+c]+u*(track[j+c]-track[i+c])
        // Grow only after clearing the port. Return to the exact pickup size at handoff.
        val lag=wheel.age-wheel.launchTime
        val t=NoelWheel.ease(lag/NoelWheel.APPROACH)
        val outside=NoelWheel.ease((value(0)-.28f)/.30f)
        out.set(value(0),value(1),value(2),size=width*value(7)*(1f+.28f*outside*(1f-t)))
        out.rotation(track[i+3],track[i+4],track[i+5],track[i+6],
            track[j+3],track[j+4],track[j+5],track[j+6],u)
        out.parent(pose)
        // Preserve both authored holds. Only then float to a reachable point in front of the viewer.
        if(lag<=0f)return
        if(delivered!=wheel.issue){
            // Anchor once: a gift must not retreat when the user leans in to grasp it.
            val vx=sin(facing);val vz=cos(facing)
            receive.set(eye.x-.19f*vz-.45f*vx,eye.y-.245f,eye.z+.19f*vx-.45f*vz)
            delivered=wheel.issue
        }
        out.x+=(receive.x-out.x)*t
        out.z+=(receive.z-out.z)*t
        out.y+=(receive.y+.012f*sin(3.6f*lag)-out.y)*t+.054f*sin(PI.toFloat()*t)
        val yaw=.5f*atan2(eye.x-out.x,eye.z-out.z)
        out.rotation(out.qx,out.qy,out.qz,out.qw,0f,sin(yaw),0f,cos(yaw),t)
    }
}
