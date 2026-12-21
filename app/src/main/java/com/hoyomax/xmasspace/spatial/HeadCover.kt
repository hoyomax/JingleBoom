package com.hoyomax.xmasspace.spatial

/** Local metrical fits relative to the tracked brim (Y up, +Z towards nose).
 * Catalogue keys 0..11 are the original hats, 12 is snow, 13..17 are gifts.
 * The face and chin, not ears, antlers, legs or a translucent shell, set the fit.
 * Keep rack, grip, breech and launch sizes independent of the fitted dimensions. */
internal class HeadCover private constructor(
    val key:Int,
    baseX:Float,baseY:Float,baseZ:Float,
    baseSx:Float,baseSy:Float,baseSz:Float,
    baseCrest:Float, val lining:Int
) {
    // Fit once in head-local metres. The GLB origins vary from the bottom
    // seam to the middle of the face, so scaling around them would lift the chin.
    val effect=giftEffect(key)
    val x=baseX*WEAR_SCALE
    val y=wearY(baseY)
    val z=wearZ(baseZ)
    val sx=baseSx*WEAR_SCALE
    val sy=baseSy*WEAR_SCALE
    val sz=baseSz*WEAR_SCALE
    val crest=wearY(baseCrest)

    companion object {
        const val WEAR_SCALE=1.30f
        // Midpoint of the same skull envelope used by HeadOccluder.
        const val CENTER_Y=-.0735f
        const val CENTER_Z=.024f
        fun wearY(value:Float)=CENTER_Y+(value-CENTER_Y)*WEAR_SCALE
        fun wearZ(value:Float)=CENTER_Z+(value-CENTER_Z)*WEAR_SCALE

        private val fits=arrayOfNulls<HeadCover>(18).apply {
            this[2] = HeadCover(2, .000f,-.232f,.047f, 1.33f,1.72f,1.55f, .298f,0x764f32)
            this[3] = HeadCover(3, .010f,-.232f,.025f, 1.47f,1.70f,1.55f, .185f,0x884319)
            this[8] = HeadCover(8, .006f,-.236f,.017f, 1.36f,1.53f,1.58f, .200f,0x951a13)
            this[9] = HeadCover(9, .000f,-.238f,.026f, 1.38f,1.49f,1.37f, .165f,0x8d1318)
            this[13] = HeadCover(13, .000f,-.047f,.029f, 3.05f,3.33f,3.35f, .150f,0xa44912)
            this[14] = HeadCover(14, .000f,-.060f,.083f, 4.00f,4.38f,3.77f, .200f,0x274b70)
            this[15] = HeadCover(15, .000f,-.047f,.038f, 2.83f,3.30f,3.08f, .148f,0x221d27)
            this[16] = HeadCover(16, .000f,-.074f,.025f, 2.54f,2.80f,3.83f, .092f,0x843e1b)
            this[17] = HeadCover(17, .000f,-.038f,.015f, 3.15f,3.57f,3.85f, .173f,0x9f3b0f)
        }
        fun forWinter(winter:Int):HeadCover? = if(winter in 1..12) fits[winter-1] else null
        fun forProp(prop:Int):HeadCover? = if(prop in 1..5) fits[12+prop] else null
        fun read(out:FloatArray,slot:Int):HeadCover? =
            forProp(SimFrame.hoodProp(out,slot)) ?: forWinter(SimFrame.winterId(out,slot))

        // Let the model recoil into the sparkles. Never leave a floating face.
        fun releaseScale(age:Float):Float {
            val k=((age-.11f)/.36f).coerceIn(0f,1f)
            val pulse=(age/.20f).coerceIn(0f,1f)
            return (1f+.32f*pulse*(1f-pulse))*(1f-k*k*(3f-2f*k))
        }
        fun blend(seconds:Float):Float {
            val u=((seconds-.085f)/.26f).coerceIn(0f,1f)
            return u*u*(3f-2f*u)
        }
        const val LINER_X=1.10f
        const val LINER_Y=1.09f
        const val LINER_Z=.60f
        const val LINER_REAR=.54f
        const val LINER_JAW=.55f
        const val LINER_FACE=.63f
        const val LINER_DY=.006f
        const val LINER_DZ=-.010f
    }
}
