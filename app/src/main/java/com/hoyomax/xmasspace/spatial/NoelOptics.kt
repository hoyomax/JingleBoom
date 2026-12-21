package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** One clockwise circuit, measured in diode pitches. The phase is independent of
 * the framerate and is shared by all keys, including those behind the drum. */
internal class NoelOptics {
    companion object {
        const val COUNT=36
        private const val GOLD=COUNT+1
        const val FRAMES=GOLD+8
        fun gold(frame:Int)=frame>=GOLD
        const val PLANE=.04065f
        private const val HALF=.066f
        private const val BEND=.0135f
        private const val RUN=HALF-BEND
        private const val PITCH=(2*RUN+BEND*1.5707963268f)/9f

        // Same arc-length parameterization as key_glass.diode(). Tx,Ty is the
        // tangent. Trim the outer two corners of each lens's footprint on bends.
        class Cell(j:Int) {
            private val side=j/9
            private val arc=(j%9+.5f)*PITCH-BEND*.7853981634f
            private val turn=(arc-arc.coerceIn(0f,2*RUN))/BEND
            private val a=arc.coerceIn(0f,2*RUN)-RUN+BEND*sin(turn)
            private val b=RUN+BEND*cos(turn)
            val x=when(side){0->a;1->b;2->-a;else->-b}
            val y=when(side){0->b;1->-a;2->-b;else->a}
            val tx=cos(side*1.5707963268f+turn)
            val ty=-sin(side*1.5707963268f+turn)
            val radius=if(turn!=0f).00522f else .0061f
        }
        val cells=Array(COUNT){Cell(it)}

        fun light(frame:Int,j:Int):Float {
            if(gold(frame))return .09f+.13f*(frame-GOLD)
            if(frame==COUNT)return 1f
            // A compact bright head, a longer amber wake and a dim, live baseline.
            // Wrap signed distance before evaluating, including the 35 -> 0 seam.
            val d=(frame-j+18).mod(COUNT)-18
            val u=d/(if(d<0)3.7f else 10.5f)
            val a=(1f-abs(u)).coerceAtLeast(0f)
            return .048f+.952f*a*a*(3f-2f*a)
        }
    }
    private var position=0f
    private var last=-1f
    fun step(time:Float,spin:Float,fill:Float) {
        if(last>=0f){
            val rate=15f+min(abs(spin)*.31f,10f)+13f*fill
            position=(position+(time-last).coerceIn(0f,.15f)*min(34f,rate)).mod(COUNT.toFloat())
        }
        last=time
    }
    // One warm wave travels out in both directions from the winning key.
    // Calculate it from the output clock, so culling never restarts the wave.
    fun frame(i:Int,releaseAge:Float,winner:Int=i):Int {
        if(releaseAge in 0f.. .72f) {
            val n=abs(i-winner)
            val hop=min(n,18-n)
            if(hop==0 && releaseAge<.085f)return COUNT
            if(hop<=3) {
                val u=releaseAge-.080f*hop
                if(u in 0f.. .42f) {
                    val gain=if(hop==0)1f else NoelWheel.ease(u/.078f)*(1f-.14f*hop)
                    val v=gain*(1f-NoelWheel.ease((u-.17f)/.25f))
                    if(v>.04f)return GOLD+(v*7f).roundToInt()
                }
            }
        }
        return (position.toInt()+5*(i-2)).mod(COUNT)
    }
}
