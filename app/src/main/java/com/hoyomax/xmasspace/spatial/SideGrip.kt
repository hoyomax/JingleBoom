package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Model-space middle of the ribbed wrap, in metres. +Z points to the
 * player's left. Keep this anchor fixed throughout hand flexion. */
internal object SideGrip {
    const val X=.060f
    const val Y=-.055f
    const val Z=.158f

    fun align(arm:GiftPose,offset:GiftPose){
        // Apply a slight roll for the dial before solving the inverse offset.
        offset.set(0f,0f,0f,sin(-.125f),0f,0f,cos(-.125f))
        offset.parent(arm)
        arm.set(offset.x,offset.y,offset.z,offset.qx,offset.qy,offset.qz,offset.qw,offset.scale)
        offset.set(-X,-Y,-Z)
        offset.parent(arm)
        arm.set(offset.x,offset.y,offset.z,offset.qx,offset.qy,offset.qz,offset.qw,offset.scale)
    }
    fun palm(input:FloatArray,axis:Int):Float {
        val b=SimFrame.IN_RIGHT_HAND+axis
        // Mid-palm plus a small bias towards the middle proximal. Fingertips
        // move too far on closing to serve as the weapon's pivot.
        return .72f*input[b+14]+.28f*input[b+21]
    }
}
