package com.hoyomax.xmasspace.spatial

/** The depth mask has to precede ordinary hats on a person. For a gift
 * at the port or in a hand, use the GLB passes (including its real glass). */
internal object HatPass {
    fun ordered(style:Int,phase:Int,rackOnly:Boolean):Boolean {
        val winter=style-SimFrame.STYLE_COUNT+1
        return !rackOnly && phase==SimFrame.HAT_WORN && winter!=6 &&
            HeadCover.forWinter(winter)==null
    }
}
