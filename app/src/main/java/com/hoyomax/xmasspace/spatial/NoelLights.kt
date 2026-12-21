package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** The rig supplies a coloured, dim baseline. Move actual luminous geometry,
 * including the brighter leading die, rather than swapping otherwise identical
 * static meshes that differ only in vertex colour. One draw for the whole drum. */
internal class NoelLights {
    val data=VolumeBuffer(18*NoelOptics.COUNT*2,true)
    private val clock=NoelOptics()
    private var pulse=1f
    private val gold=ink04(0xffda76)
    private val warm=ink04(0xfff6d9)
    private val sn=FloatArray(18){ sin((it-2)*NoelWheel.STEP) }
    private val cs=FloatArray(18){ cos((it-2)*NoelWheel.STEP) }

    fun step(time:Float,boost:Float,spin:Float){
        data.reset()
        clock.step(time,spin,boost)
        pulse=.72f+.20f*sin(time*14f)
    }
    fun key(i:Int,releaseAge:Float,winner:Int,travel:Float) {
        val frame=clock.frame(i,releaseAge,winner)
        val r=NoelWheel.KEY_RADIUS-NoelWheel.TRAVEL*travel+NoelOptics.PLANE
        val tint=if(NoelOptics.gold(frame))gold else warm
        for(j in NoelOptics.cells.indices) {
            val light=NoelOptics.light(frame,j)
            if(light<.105f)continue
            val cell=NoelOptics.cells[j]
            val radius=cell.radius*(.40f+.60f*light)
            lens(cell,sn[i],cs[i],r,radius,dim04(tint,light))
            // A second hot centre for the leading diode and a visible moving
            // silhouette even if the device clamps the emissive vertex colours.
            if(frame==j)lens(cell,sn[i],cs[i],r+.0002f,radius*pulse,-1)
        }
    }
    private fun lens(d:NoelOptics.Companion.Cell,sn:Float,cs:Float,r:Float,radius:Float,color:Int){
        val out=data.packed
        var k=data.used
        for(c in 0..3){
            val x=if(c and 1==0)-radius else radius
            val y=if(c<2)-radius else radius
            val h=d.y+d.ty*x+d.tx*y
            out[k++]=(d.x+d.tx*x-d.ty*y).toRawBits()
            out[k++]=(cs*h-sn*r).toRawBits()
            out[k++]=(sn*h+cs*r).toRawBits()
            out[k++]=color
            out[k++]=if(c and 1==0)0 else 1f.toRawBits()
            out[k++]=if(c<2)0 else 1f.toRawBits()
        }
        data.used=k
    }
}
