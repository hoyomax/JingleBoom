package com.hoyomax.xmasspace.spatial

/** Left HandSnapshot. Measure extension along each metacarpal in stage space.
 * The thumb belongs to the crank / jet pinch, never to a scroll gesture.
 * Keep the leading tip while scrolling so adding a finger cannot jerk the rim. */
internal class NoelFingers {
    var tip=4; private set
    private var mask=0

    private fun extended(p:FloatArray,t:Int,base:Int,bit:Int,other:Int=base):Int {
        val bx=(p[base]+p[other])*.5f
        val by=(p[base+1]+p[other+1])*.5f
        val bz=(p[base+2]+p[other+2])*.5f
        val x=bx-p[18];val y=by-p[19];val z=bz-p[20]
        val length2=x*x+y*y+z*z
        if(length2 !in .0016f.. .0256f)return 0
        val dx=p[t]-bx;val dy=p[t+1]-by;val dz=p[t+2]-bz
        val size2=dx*dx+dy*dy+dz*dz
        if(size2 !in .0009f.. .0196f)return 0
        // Hysteresis in palm lengths avoids chatter near the curl threshold.
        val threshold=if(mask and bit!=0).28f else .39f
        return if(x*dx+y*dy+z*dz>threshold*length2)bit else 0
    }
    fun sample(p:FloatArray,tracked:Boolean):Int {
        if(!tracked){mask=0;tip=4;return 0}
        val old=mask
        // Ring MCP is halfway between middle and little in the packed skeleton.
        mask=extended(p,4,24,1) or extended(p,7,21,2) or
            extended(p,30,21,4,27) or extended(p,33,27,8)
        val n=Integer.bitCount(mask)
        if(n<2){tip=4;return if(mask==1)1 else 0}
        val current=when(tip){4->1;7->2;30->4;else->8}
        if(Integer.bitCount(old)<2 || mask and current==0) {
            tip=when {mask and 1!=0->4;mask and 2!=0->7;else->30}
        }
        return n
    }
}
