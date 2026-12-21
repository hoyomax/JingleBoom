package com.hoyomax.xmasspace.spatial

import java.io.DataInputStream
import kotlin.math.*

/** A single moving, indexed HoneyLens. Its positions, four morph targets,
 * colours, bubbles and UVs come from the actual rig. All keys use the same
 * vertex buffers, independent of the SDK's per-instance morph state. */
internal class NoelHoney(stream:DataInputStream) {
    class Layer(src:DataInputStream) {
        val vertices=src.readInt().also{require(it in 3..8192)}
        private val ids=IntArray(src.readInt().also{require(it in 3..49152 && it%3==0)}){
            src.readUnsignedShort().also{require(it<vertices)}
        }
        val data=VolumeBuffer(ids.size/3,true,ids,vertices)
        private val points=FloatArray(vertices*7)
        init {
            for(i in 0 until vertices){
                for(j in 0..6)points[i*7+j]=src.readFloat()
                val p=i*6
                data.packed[p]=points[i*7].toRawBits()
                data.packed[p+4]=src.readInt()
                data.packed[p+5]=src.readInt()
                var rgba=0
                for(k in 0..3)rgba=rgba or (src.readUnsignedByte() shl (8*k))
                data.packed[p+3]=rgba
            }
        }
        fun pose(sn:Float,cs:Float,r:Float,w:List<Float>){
            val a=w[0];val b=w[1];val c=w[2];val d=w[3]
            val src=points
            val dst=data.packed
            for(i in 0 until vertices){
                val k=i*7
                val y=src[k+1]-.0625f+src[k+3]*a+src[k+4]*b+src[k+5]*c+src[k+6]*d
                val z=r+src[k+2]
                dst[i*6+1]=(cs*y-sn*z).toRawBits()
                dst[i*6+2]=(sn*y+cs*z).toRawBits()
            }
            data.used=dst.size
        }
    }
    private val morph=NoelSyrup()
    init {require(stream.readInt()==0x484e5931)}
    val body=Layer(stream)
    val air=Layer(stream)
    fun pose(i:Int,travel:Float,fill:Float) {
        val angle=(i-2)*NoelWheel.STEP
        val r=NoelWheel.KEY_RADIUS-travel*NoelWheel.TRAVEL+.04460f
        val sn=sin(angle);val cs=cos(angle)
        morph.sample(fill)
        body.pose(sn,cs,r,morph.weights)
        air.pose(sn,cs,r,morph.weights)
    }
}
