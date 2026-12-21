package com.hoyomax.xmasspace.spatial

import kotlin.math.abs

/** Compare to the last submitted pose, so small steps accumulate. These are
 * local ornament angles only. The drum, keys and hand colliders run every frame. */
internal class NoelPoseCache {
    private val pitch=FloatArray(54+36*4){Float.NaN}
    private val side=FloatArray(pitch.size)
    fun reset(){pitch.fill(Float.NaN)}
    private fun close(a:Float,b:Float,limit:Float):Boolean {
        val d=abs(a-b)
        return d<limit || abs(d-6.2831855f)<limit
    }
    fun changed(i:Int,a:Float,b:Float=0f):Boolean {
        val limit=if(i<54).010f else .005f
        if(close(a,pitch[i],limit) && close(b,side[i],limit))return false
        pitch[i]=a;side[i]=b
        return true
    }
    inline fun submit(h:NoelSway,angle:Float,write:(Int,Int,Float,Float)->Unit) {
        for(k in h.leaves.indices) {
            val a=h.leaves[k]
            if(changed(k,a))write(0,k,a,0f)
        }
        for(j in h.ties.indices) {
            val a=h.ties[j]-angle;val b=h.cords[j]-h.ties[j]
            val c=h.bows[j]-h.cords[j];val d=h.bells[j]-h.bows[j]
            if(changed(54+j,a,h.sway[j]))write(1,j,a,h.sway[j])
            if(changed(90+j,b))write(2,j,b,0f)
            if(changed(126+j,c,h.twist[j]))write(3,j,c,h.twist[j])
            if(changed(162+j,d))write(4,j,d,0f)
        }
    }
}
