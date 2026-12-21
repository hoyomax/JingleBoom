package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Floor anchor is fixed at the opening snap. Palm test uses right-hand joint ordering. */
internal class MagneticMount(private val frames:Array<FloatArray>) {
    companion object {
        const val FLOOR_SCALE=1.18f
        // Times of contact in the 900 Hz solve, see Tools/GiftPile/deck_drop.py.
        const val FIRST=654f/900f
        const val REAR=758f/900f
        const val ROCK=884f/900f
        const val LAST=941f/900f
        const val SLEEP_FRAME=145
        // Preserve the deck coordinate convention of the 180-pose asset.
        fun readLanding(f:java.io.DataInputStream, frames:Array<FloatArray>) {
            for(row in frames) {
                for(i in row.indices)row[i]=f.readFloat()
                row[0]-=.72f
            }
        }
    }
    private val floor=GiftPose()
    private val ground=GiftPose()
    private var dwell=0f
    private var elapsed=-1f
    var time=-1f;private set
    val armed get()=time>=SLEEP_FRAME/90f
    val drawing get()=elapsed>=0f
    val mounted get()=elapsed>=.635f
    val covering get()=elapsed>=.57f
    val mountAge get()=elapsed-.635f

    fun facing(input:FloatArray):Boolean{
        val h=SimFrame.IN_RIGHT_HAND
        if(input[h]<.5f || input[SimFrame.IN_INTERRUPTED]>.5f)return false
        for(j in 1..35) if(!input[h+j].isFinite())return false
        fun diff(i:Int,j:Int)=input[h+i]-input[h+j]
        fun d2(i:Int,j:Int):Float {
            val x=diff(i,j);val y=diff(i+1,j+1);val z=diff(i+2,j+2)
            return x*x+y*y+z*z
        }
        val hand=d2(21,18)
        if(hand !in .0022f.. .020f || d2(1,4)<.34f*hand || d2(4,33)<.55f*hand || d2(1,14)<.24f*hand)return false
        if(d2(4,18)<2.15f*hand || d2(7,18)<2.35f*hand || d2(30,18)<2.10f*hand || d2(33,18)<1.65f*hand)return false
        val ax=diff(24,27);val ay=diff(25,28);val az=diff(26,29)
        val bx=diff(21,18);val by=diff(22,19);val bz=diff(23,20)
        val nx=ay*bz-az*by;val ny=az*bx-ax*bz;val nz=ax*by-ay*bx
        val x=ground.x-input[h+14];val y=ground.y-input[h+15];val z=ground.z-input[h+16]
        val dot=nx*x+ny*y+nz*z
        return dot>0f && dot*dot>.49f*(nx*nx+ny*ny+nz*nz)*(x*x+y*y+z*z)
    }

    fun step(input:FloatArray,observer:GiftPose,baseY:Float,dt:Float,arm:GiftPose?,result:GiftPose):Boolean{
        if(time<0f){
            if(!baseY.isFinite())return false
            floor.set(observer.x,baseY,observer.z,0f,observer.qy,0f,observer.qw)
            time=0f
        }else time+=dt
        if(time<FIRST && baseY.isFinite())floor.y=baseY
        if(!armed || time-dt<SLEEP_FRAME/90f || drawing && !mounted){
            ground.sample(frames,min(time*90f,145f));ground.parent(floor)
        }
        if(!drawing && armed){
            if(arm!=null && facing(input))dwell+=dt else dwell=0f
            if(dwell>=.132f) elapsed=0f
        }
        if(drawing && arm==null && !mounted){elapsed=-1f;dwell=0f}
        if(drawing && arm!=null) {
            elapsed+=dt
            if(!mounted) {
                ground.sample(frames,min(179f,145f+elapsed*90f))
                ground.parent(floor)
                val u=((elapsed-34f/90f)/.257f).coerceIn(0f,1f)
                val f=u*u*u*(10f+u*(6f*u-15f))
                val arc=4f*f*(1f-f)
                result.set(ground.x+(arm.x-ground.x)*f+.14f*arc*(1f-2f*floor.qy*floor.qy),
                    ground.y+(arm.y-ground.y)*f+.16f*arc,
                    ground.z+(arm.z-ground.z)*f-.28f*arc*floor.qy*floor.qw,
                    size=FLOOR_SCALE+(arm.scale-FLOOR_SCALE)*f)
                result.rotation(ground.qx,ground.qy,ground.qz,ground.qw,arm.qx,arm.qy,arm.qz,arm.qw,f)
            } else {
                // Keep the bore exactly parallel to the forearm. Short seating kick only along the bore.
                val kick=.021f*sin(52f*mountAge)*exp(-21f*mountAge)
                result.set(kick,0f,0f);result.parent(arm)
            }
        } else if(!mounted)result.set(ground.x,ground.y,ground.z,ground.qx,ground.qy,ground.qz,ground.qw,FLOOR_SCALE)
        else return false
        return true
    }
}
