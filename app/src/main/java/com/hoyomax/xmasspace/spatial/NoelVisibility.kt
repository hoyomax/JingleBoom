package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Reject a key only when every ray from its unpressed geometry to either eye
 * crosses the continuous opaque wall of the current Noel drum. No view-angle
 * heuristic. Re-evaluate in drum coordinates every frame, including relocation. */
internal class NoelVisibility {
    companion object {
        private const val CENTER=.570f
        private const val KEY_RADIUS=.090f
        private const val KEY_HALF_WIDTH=.082f
        private const val EYE_MARGIN=.070f
        private const val WALL_HALF_WIDTH=.095f
        private const val INNER_RADIUS=.520f
    }
    private val sy=FloatArray(18){-sin((it-2)*NoelWheel.STEP)}
    private val cz=FloatArray(18){cos((it-2)*NoelWheel.STEP)}
    private var previous=0
    var hidden=0;private set

    // The key starts outside the 0.533 m circumscribed wall. At fraction
    // t toward both eyes we need to be fully inside its 0.531 m inscribed
    // radius, still within the wall's axial span. Otherwise keep it visible.
    fun sample(x:Float,y:Float,z:Float,protectedKey:Int):Int {
        previous=hidden
        hidden=0
        if(!x.isFinite() || !y.isFinite() || !z.isFinite())return previous
        val distance=sqrt(y*y+z*z)
        if(distance<.68f)return previous
        val t=minOf(.29f,.40f/(distance+CENTER),
            (WALL_HALF_WIDTH-KEY_HALF_WIDTH)/max(.001f,abs(x)+EYE_MARGIN-KEY_HALF_WIDTH))
        val r=(1f-t)*CENTER
        val reach=INNER_RADIUS-((1f-t)*KEY_RADIUS+t*EYE_MARGIN)
        // The spherical test is deliberately loose near a side view.
        // The oriented box below bounds all authored vertices plus the lens.
        val front=(1f-t)*.595f
        val back=(1f-t)*.542f
        val half=(1f-t)*.082f
        val inner=INNER_RADIUS-t*EYE_MARGIN
        if(front-t*distance>=inner)return previous
        val cy=t*y;val czEye=t*z
        for(i in sy.indices) {
            if(i==protectedKey)continue
            val mask=1 shl i
            val cutoff=if(previous and mask==0)reach-.012f else reach
            val dy=r*sy[i]+cy;val dz=r*cz[i]+czEye
            if(dy*dy+dz*dz<cutoff*cutoff){
                hidden=hidden or mask
                continue
            }
            // Test all corners at a common distance towards both eyes.
            // The disk is convex, so this covers the entire key, not its centre.
            val radial=cy*sy[i]+czEye*cz[i]
            val tangent=abs(cy*cz[i]-czEye*sy[i])+half
            val outer=max(abs(radial+back),abs(radial+front))
            val safe=if(previous and mask==0)inner-.006f else inner
            if(outer*outer+tangent*tangent<safe*safe)hidden=hidden or mask
        }
        return previous xor hidden
    }
}
