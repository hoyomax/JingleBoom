package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** The amber caustic of the
 * liquid projected onto the glass. Only the selected lens needs a stream.
 * Both layers share the physical key's local +Y, including side presses. */
internal class NoelCaustic {
    val data=VolumeBuffer(SEGMENTS*4)
    private val amber=ink04(0x963908)
    private val depth=ink04(0x632105)
    private val crest=ink04(0xffcc62)
    private val edge=ink04(0xfff8c2)

    fun draw(fill:Float) {
        data.reset()
        if(!fill.isFinite() || fill<=0f)return
        val u=fill.coerceIn(.022f,1f)
        val level=-HALF+2*HALF*u
        val wave=min(.0032f,min(u,1-u)*.037f)
        var lo=0f;var hi=0f;var left=0f
        for(j in 0..SEGMENTS){
            val x=HALF*(2f*j/SEGMENTS-1f)
            val d=max(0f,abs(x)-(HALF-RADIUS))
            val rim=HALF-RADIUS+sqrt(max(0f,RADIUS*RADIUS-d*d))
            val y=(level+wave*sin(10f*u+x*54f)+d*.23f*(1f-u)).coerceIn(-rim,rim)
            if(j>0 && (y> -rim || hi>lo)){
                val l=max(lo,hi-.0031f)
                val r=max(-rim,y-.0031f)
                band(left,x,lo,-rim,l,r,depth,amber)
                band(left,x,l,r,hi,y,crest,edge)
            }
            left=x;lo=-rim;hi=y
        }
    }
    private fun band(x:Float,b:Float,y:Float,d:Float,top:Float,end:Float,c:Int,t:Int){
        data.vertex(x,y,Z,c);data.vertex(b,d,Z,c);data.vertex(b,end,Z,t)
        data.vertex(x,y,Z,c);data.vertex(b,end,Z,t);data.vertex(x,top,Z,t)
    }
    companion object {
        const val SEGMENTS=12
        const val HALF=.0615f
        const val RADIUS=.0115f
        // 0.32 mm in front of the lens. No coplanar faces or reliance on
        // transparent sort order between the morph mesh and its cover.
        const val Z=.05565f
    }
}
