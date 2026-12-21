package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Standalone JVM replay, no mock headset and no app/Android dependencies. */
object VolumeProbe {
    @JvmStatic fun main(args: Array<String>) {
        val world=VolumeWorld()
        for ((h,p) in listOf(1 to 0,0 to 1,5 to 0,6 to 0,5 to 4,6 to 4)) {
            var peak=0;var wake=0;var glow=0;var drops=0;var activated=0
            val costs=LongArray(12*444)
            for (round in 0..11) {
                world.clear()
                for (frame in 0..443) {
                    val t=frame/72f
                    val start=System.nanoTime()
                    world.begin(t,0f,1.64f,0f,0f)
                    for (i in 0..9) {
                        val hat=i<6
                        val visible=if (hat) i<h else i-6<p
                        val key=if (hat) (round+i)%12 else 12+(i+round)%6
                        val flying=frame in 16..59
                        val hit=frame>=60
                        val phase=min(1f,max(0f,(frame-16)/44f))
                        world.advance(i,key,flying,hit,hat && frame in 2..15,visible,
                            (i-3)*.27f*phase,1.5f+.45f*sin(phase*3.14f),-.54f-1.73f*phase,1f,frame==0)
                        val lane=world.lanes[i]
                        if (lane.fresh) activated++
                        check(lane.fresh==(visible && frame==60))
                        if (frame==60 && visible) check(if (hat) lane.active else world.lanes.any { it.active && it.key==key })
                        if (frame==443) check(!lane.active && lane.count==0)
                    }
                    world.finish()
                    val o=world.solid
                    val l=world.light
                    o.seal(); l.seal();world.flight.seal()
                    costs[round*444+frame]=System.nanoTime()-start
                    if (frame==443) check(o.used==0 && l.used==0 && world.flight.used==0)
                    for (g in arrayOf(o,l,world.flight)) {
                        check(g.used%12==0)
                        for (u in 0 until g.used step (if(g.atlas)6 else 4)) for (v in 0..2) {
                            val coord=Float.fromBits(g.packed[u+v])
                            check(coord.isFinite() && abs(coord)<10f)
                        }
                        for (u in g.used until g.packed.size) check(g.packed[u]==0)
                    }
                    peak=max(peak,o.used/12)
                    glow=max(glow,l.used/12)
                    wake=max(wake,world.flight.used/12)
                    drops+=o.dropped+l.dropped+world.flight.dropped
                }
            }
            check(activated==(h+p)*12)
            costs.sort()
            println("hats=$h props=$p impacts=$activated peakSurface=$peak peakLight=$glow peakFlight=$wake rejected=$drops PC_p95_us="+costs[costs.size*95/100]/1000)
        }
        for (i in 0..9) {
            val lane=world.lanes[i]
            world.clear()
            for (j in 0..7) {
                world.begin(j/72f,0f,1f,0f,0f)
                if (j==4) world.clear()
                world.advance(i,if (i<6) 0 else 12,j==5,j!=5,false,j!=1,0f,1.5f,-2f,1f,j==0||j==4)
                world.finish()
                check(lane.fresh==(j==6))
            }
        }
        world.clear()
        // Native updateTrayReplenish reuses the physical slot one frame after contact.
        for (f in 0..160) {
            world.begin(f/72f,0f,1.64f,0f,0f)
            val j=f/9
            val fire=f%9==3 && j<4
            world.advance(6,if (fire) 14+j else 12,false,fire,false,true,
                if (fire) j*.27f else 0f,1.47f,if (fire) -2f else -.4f,1f,f==0)
            world.finish()
            if (f==42) for (k in 0..3) {
                val b=world.lanes[10+k]
                check(b.active && b.key==14+k && b.x==k*.27f && b.z== -2f)
            }
            if (f==160) check(world.lanes.none { it.active })
        }
        println("PASS four consecutive impacts, immediate physical slot reuse and expiry")
        println("PASS transitions, finite geometry, idle, pooled tail reset, lost tracking, A/B latch")
    }
}
