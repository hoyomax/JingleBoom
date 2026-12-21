package com.hoyomax.xmasspace.spatial

import java.io.DataOutputStream
import java.io.File
import kotlin.math.ceil

/** Export the exact in-app POS3/RGBA triangle streams, without Android or SDK stubs. */
fun main(args: Array<String>) {
    val dir=File(args.first()).apply { mkdirs() }
    val w=VolumeWorld()
    fun dump(name:String) {
        DataOutputStream(File(dir,"$name.bin").outputStream().buffered()).use { out ->
            for (g in arrayOf(w.solid,w.light,w.flight)) {
                g.seal()
                check(g.dropped==0)
                out.writeInt(g.used)
                for (i in 0 until g.used) out.writeInt(g.packed[i])
            }
        }
    }
    val items=(0..17).filter { it!=12 }
    File(dir,"themes.txt").writeText(items.joinToString("\n") { "$it "+giftEffect(it) })
    for(item in items) {
        w.clear()
        for(n in 0..44) {
            val t=(n-44)/72f
            w.begin(t+2f,0f,1.6f,0f,0f)
            w.advance(0,giftEffect(item),true,false,false,true,.60f+3.8f*t,1.35f+.35f*t,-2f-.32f*t,1f,n==0)
            w.finish()
        }
        dump("item$item")
    }
    // Optional 72 Hz single-flight captures for the four-up side camera.
    // Offsetting the camera alongside the lane keeps the same perspective for every hat.
    if("--compare" in args)for(item in 0..11){
        w.clear()
        for(n in 0 until 96){
            val t=(n-44)/72f
            w.begin(t+2f,3.8f*t,1.6f,0f,0f)
            w.advance(0,item,true,false,false,true,.60f+3.8f*t,1.35f+.35f*t,-2f-.32f*t,1f,n==0)
            w.finish()
            dump("side_${item}_$n")
        }
    }
    val shots=doubleArrayOf(27.80,39.73,50.56)
    val from=arrayOf(floatArrayOf(.5166f,.9328f,1.2736f),floatArrayOf(.4257f,.9846f,1.2452f),floatArrayOf(.5500f,.9028f,1.2528f))
    val to=arrayOf(floatArrayOf(1.32f,4.20f,1.85f),floatArrayOf(.59f,4.6f,1.72f),floatArrayOf(1.92f,4.7f,1.9f))
    for(j in shots.indices) {
        w.clear()
        val key=giftEffect(intArrayOf(2,14,0)[j])
        val start=ceil(shots[j]*72).toInt()
        for(n in start..start+162) {
            val t=(n/72.0-shots[j]).toFloat()
            val u=(t/.925f).coerceIn(0f,1f)
            // Native sighted-launch cubic. Both control points lie on the bore axis.
            val v=3*(1-u)*(1-u)*u*.46f+3*(1-u)*u*u*.80f+u*u*u
            fun p(axis:Int)=from[j][axis]*(1f-v)+to[j][axis]*v
            w.begin(n/72f,.23f,1.57f,.018f,0f)
            w.advance(0,key,t<.925f,t>=.925f,false,true,p(0),p(2)-.092f,-p(1),1f,n==start)
            // Match the three preview models' crests. Include the matching landing burst.
            w.lanes[0].crest=when(j) { 0 -> .409f; 1 -> .282f; else -> .35f }
            w.finish()
            if(n%3==0) dump("frame"+n/3)
        }
    }
}
