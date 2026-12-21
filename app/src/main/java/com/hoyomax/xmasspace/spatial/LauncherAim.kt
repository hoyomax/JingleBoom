package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Stay in stage space until an explicit recenter. Vertical head bob and gaze don't move the rack. */
internal class RackAnchor {
    val pose=GiftPose()
    private var set=false
    fun sample(x:Float,y:Float,z:Float,yawHalf:Float,calibrated:Boolean,recenter:Boolean) {
        if(!set || recenter){
            pose.set(x,y,z,0f,sin(yawHalf),0f,cos(yawHalf))
            set=calibrated
        }
    }
}

/** One-Euro-like error-adaptive filter on a unit direction, independent of eye tracking. */
internal class LauncherAim {
    var dx=0f; private set
    var dy=0f; private set
    var dz=-1f; private set
    var px=0f; private set
    var py=0f; private set
    var pz=0f; private set
    var size=MagneticMount.FLOOR_SCALE;private set
    private var ready=false
    fun reset(){ready=false}
    fun update(dt:Float,x:Float,y:Float,z:Float,vx:Float,vy:Float,vz:Float,scale:Float){
        val n=sqrt(vx*vx+vy*vy+vz*vz)
        if(!n.isFinite() || n<.001f)return
        val a=vx/n;val b=vy/n;val c=vz/n
        val wx=x-px;val wy=y-py;val wz=z-pz
        val d=sqrt(wx*wx+wy*wy+wz*wz)
        if(!ready || d>.28f){
            dx=a;dy=b;dz=c;px=x;py=y;pz=z;size=scale;ready=true
            return
        }
        val t=dt.coerceIn(.001f,.05f)
        val pa=(1f-exp(-t*(13f+55f*(d/.05f).coerceAtMost(1f))))*(1f-.0009f/d.coerceAtLeast(.0009f))
        px+=wx*pa;py+=wy*pa;pz+=wz*pa
        // Reject a flipped elbow estimate. Local -X always points out of the muzzle.
        val dot=(dx*a+dy*b+dz*c).coerceIn(-1f,1f)
        if(dot>-.05f){
            val error=sqrt(2f*(1f-dot))
            val speed=8f+35f*((error-.024f)/.20f).coerceIn(0f,1f)
            val k=min(.19f/error.coerceAtLeast(.19f),1f-exp(-t*speed))*
                (1f-.0055f/error.coerceAtLeast(.0055f))
            dx+=(a-dx)*k;dy+=(b-dy)*k;dz+=(c-dz)*k
            val inv=1f/sqrt(dx*dx+dy*dy+dz*dz)
            dx*=inv;dy*=inv;dz*=inv
        }
        size+=(scale-size)*(1f-exp(-t*5f))
    }

    companion object {
        // Centre of the foremost SM_Bellmouth ring in carrier space (frame 139).
        // CTRL_Lift_and_kick is reset in JingleBell.bind; the telescope translates in X.
        const val MUZZLE_X=-.4015593f
        fun bore(out:GiftPose,gun:GiftPose,travel:Float=0f){
            out.set(MUZZLE_X+travel,0f,0f)
            out.parent(gun)
        }
        fun fireLoad(input:FloatArray,aim:LaserAim,item:CatalogueItem,slot:Int) {
            require(slot in 0 until item.slotCount)
            aim.write(input)
            input[SimFrame.IN_COMMAND]=SimFrame.CMD_FIRE_LOAD.toFloat()
            input[SimFrame.IN_COMMAND_ARG]=(10*item.key+slot).toFloat()
        }
        fun fire(input:FloatArray,lip:GiftPose,isHat:Boolean,slot:Int) {
            val s=SimFrame
            input[s.IN_COMMAND]=(if(isHat)s.CMD_FIRE_HAT else s.CMD_FIRE_PROP).toFloat()
            input[s.IN_COMMAND_ARG]=slot.toFloat()
            axis(lip,input,s.IN_LAUNCH_RAY)
            input[s.IN_LAUNCH_TARGET]=0f
        }
        fun axis(lip:GiftPose,ray:FloatArray,i:Int) {
            ray[i]=lip.x;ray[i+1]=lip.y;ray[i+2]=lip.z
            ray[i+3]=2f*(lip.qy*lip.qy+lip.qz*lip.qz)-1f
            ray[i+4]=-2f*(lip.qx*lip.qy+lip.qw*lip.qz)
            ray[i+5]=2f*(lip.qw*lip.qy-lip.qx*lip.qz)
        }
    }
}
