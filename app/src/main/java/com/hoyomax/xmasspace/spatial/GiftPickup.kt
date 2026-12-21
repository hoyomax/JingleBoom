package com.hoyomax.xmasspace.spatial

/** A near pinch stays eligible throughout contact. Only a recent, intentional
 * close may pull a distant gift. A one-frame tracking dropout is not a release. */
internal class GiftPickup {
    var pinched=false;private set
    var canPull=false;private set
    private var open=false
    private var missed=0f
    private var recent=0f
    private val top=GiftPose()

    fun step(dt:Float,valid:Boolean,gap:Float,holding:Boolean,interrupted:Boolean){
        recent=(recent-dt).coerceAtLeast(0f)
        if(interrupted || !valid || !gap.isFinite()){
            missed+=dt
            pinched=holding && pinched && !interrupted && missed<.09f
            open=false;recent=0f;canPull=false
            return
        }
        missed=0f
        val down=gap<(if(pinched).041f else .026f)
        if(down && !pinched && open)recent=.32f
        if(!down)recent=0f
        pinched=down
        open=!down
        canPull=down && recent>0f
    }
    fun touches(key:Int,finger:GiftPose,gift:GiftPose,radius:Float):Boolean{
        fun within(x:Float,y:Float,z:Float,r:Float):Boolean {
            val a=finger.x-x;val b=finger.y-y;val c=finger.z-z
            return a*a+b*b+c*c<=r*r
        }
        if(within(gift.x,gift.y,gift.z,radius+.025f))return true
        if(key!=CatalogueItem.CLOCK.key)return false
        // The two bells and central winding knob sit above the round dial.
        for(i in -1..1){
            top.set(i*.58f*radius,if(i==0)radius else .86f*radius,0f)
            val scale=gift.scale
            if(scale<.0001f)return false
            top.x/=scale;top.y/=scale
            top.parent(gift)
            if(within(top.x,top.y,top.z,.38f*radius+.026f))return true
        }
        return false
    }
}
