package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Exercise the same geometry on the direct shot and side view. No Android dependencies.
 * The timer includes path ingest, mesh assembly and sealing, not rendering or a GPU fence. */
object FlightProbe {
    @JvmStatic fun main(args:Array<String>) {
        println("hat,simultaneous,mode,active_triangles_peak,fixed_index_triangles,buffer_bytes_per_frame,cpu_p95_ns,dropped")
        val w=VolumeWorld()
        fun run(useAtlas:Boolean,k:Int,n:Int,report:Boolean) {
            val timings=LongArray(864)
            var peak=0; var bytes=0; var count=0
            val batches=arrayOf(w.flight,w.light,w.solid)
            w.atlasReady=useAtlas
            var record=0
            repeat(12) { rep ->
                w.clear()
                val hz=intArrayOf(72,90,120,60)[rep%4]
                for(j in 0..103) {
                    val t=j.toFloat()/hz
                    val start=System.nanoTime()
                    w.begin(t,0f,1.6f,0f,0f)
                    for(i in 0 until n) {
                        val x=if(rep%3==0) -1.8f+3.1f*t else .0f
                        val z=if(rep%3==0) -2f else -.46f-3.7f*t
                        w.advance(i,k,true,false,false,true,x,1.4f+.28f*t,z,1f,j==0)
                    }
                    w.finish()
                    var active=0; var capacity=0
                    for(g in batches) {
                        check(g.dropped==0)
                        if(g.used==0)continue
                        g.seal()
                        active+=g.used/12
                        capacity+=g.packed.size*4
                    }
                    if(j>=32)timings[record++]=System.nanoTime()-start
                    if(j>=32)check(if(useAtlas)w.flight.used>0 && w.solid.used+w.light.used==0
                                         else w.flight.used==0 && w.solid.used>0)
                    peak=max(peak,active); bytes=max(bytes,capacity)
                    count=max(count,capacity/48)
                }
            }
            check(record==timings.size)
            if(report) {
                timings.sort()
                val mode=if(useAtlas)"atlas" else "tube"
                println("${k+1},$n,$mode,$peak,$count,$bytes,${timings[record*95/100]},0")
            }
        }
        repeat(3) { for(i in 0..11){run(true,i,1,false);run(false,i,1,false)} }
        for(n in 2..6)run(true,2,n,false)
        for(i in 0..11){run(false,i,1,true);run(true,i,1,true)}
        for(n in 2..6)run(true,2,n,true)
    }
}
