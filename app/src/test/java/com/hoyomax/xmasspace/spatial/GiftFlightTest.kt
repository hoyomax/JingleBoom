package com.hoyomax.xmasspace.spatial

import kotlin.math.*
import org.junit.Assert.*
import org.junit.Test

class GiftFlightTest {
    private fun flight(): GiftFlight {
        fun frames(lid: Boolean) = Array(96) { f ->
            val y=if(f<17) 4f*(1f-f*f/289f) else 0f
            floatArrayOf(if(lid && f>18) 2f else 0f,y+if(lid) 1.25f else 0f,0f,0f,0f,0f,1f)
        }
        val pile = GiftPile(Array(96) { f ->
            Array(18) { i ->
                val sy=if (i==0) .74f+.001f*f else 1f
                floatArrayOf(.02f*i,.60f+.02f*i,.02f,0f,0f,0f,1f,1.2f,sy,1.1f)
            }
        },FloatArray(18){1.25f})
        return GiftFlight(GiftDrop(30f,17,95,1.136f,.9f,frames(false),frames(true)),pile)
    }
    private fun GiftFlight.tick(n:Int, dy:Float=1.6f, dir:Float=-1f) {
        repeat(n){advance(1f/90f,1f,dy,2f,0f,0f,dir,0f)}
    }
    @Test fun overheadAnchorsToFloorAndLaunchesOnLidContact() {
        val g=flight()
        g.tick(1)
        assertEquals(1f,g.body.x,.001f)
        assertEquals(2f,g.body.z,.005f)
        assertTrue(g.body.y>1.6f)
        g.tick(51)
        assertEquals(0f,g.body.y,.0001f)
        assertEquals(.77f,g.body.z,.001f)
        assertEquals(1.2f,g.body.scale*1.6f,.00001f)
        assertEquals(g.body.scale,g.lid.scale,0f)
        assertEquals(.852f,g.rim,.0001f)
        g.tick(73)
        assertTrue(g.launchAge<0f)
        assertEquals(2.5f,g.lid.x,.001f)
        g.tick(2)
        assertEquals(1f/90f,g.launchAge,.0001f)
    }
    @Test fun bakedCompressionAndTopFirstExtraction() {
        val g=flight()
        g.tick(120)
        assertEquals(18,g.items.size)
        val low=g.items.first()
        val high=g.items.last()
        assertEquals(.780f,low.scale*low.sy,.001f)
        assertEquals(1.1f,low.scale*low.sz,.001f)
        val y=low.y
        g.tick(58) // ~0.58 seconds into extraction, first article above rim
        assertTrue(high.y>1.24f)
        assertEquals(y,low.y,.0001f)
        g.tick(142) // last article at the top of its lift
        assertTrue(low.y>1.36f)
        g.tick(65) // damping completes before docking
        assertEquals(1f,low.sy,.0001f)
        assertEquals(1f,low.sz,.0001f)
    }
    @Test fun rejectBrokenAnimation() {
        assertThrows(IllegalArgumentException::class.java) {
            GiftPile(Array(96){Array(18){FloatArray(10)}},FloatArray(18){1f})
        }
    }
    @Test fun contactCueStaysSynchronizedWhileTurningOrSeated() {
        val g=flight()
        g.tick(114,1.05f)
        g.tick(20,1.05f,1f)
        assertEquals(8f/90f,g.launchAge,.0001f)
        g.tick(280,1.05f)
        assertTrue(g.done)
    }
    @Test fun softItemSqueezesAndReboundsWithoutScaleLeak() {
        val g=flight()
        val delay=17*GiftFlight.SPACING
        g.tick(126+((delay+.075f)*90f).roundToInt())
        val p=g.items[0]
        assertTrue(p.sy<.835f/1.20f)
        g.tick(18)
        assertTrue(p.sy>.835f/1.20f)
        g.tick(90)
        assertEquals(1f,p.sy,.0001f)
        assertEquals(1f,p.sz,.0001f)
    }
    @Test fun unavailableDocksLeaveNoDuplicates() {
        val g=flight()
        val front=setOf(0,1,11,12,13,17)
        for (i in g.docks.indices) g.docks[i].scale=0f
        repeat(720){f->
            for (i in front) g.docks[i].set((if(i<12) -.25f else .25f)+.001f*f,1.3f,-.4f,size=.48f)
            g.tick(1)
            if (g.done) {
                for ((i,a) in g.items.withIndex()) {
                    if (i in front) {
                        val b=g.docks[i]
                        assertEquals(b.x,a.x,.0001f)
                        assertEquals(b.z,a.z,.0001f)
                        assertEquals(.48f,a.scale,.001f)
                    } else assertEquals(0f,a.scale,.001f)
                }
                assertEquals(0f,g.body.scale,0f)
                return
            }
        }
        fail("Opening did not complete")
    }
    @Test fun allEighteenFlyToTheirOwnVisibleDocks() {
        val g=flight()
        for ((i,d) in g.docks.withIndex()) d.set(if(i<12) -.55f else .44f,1f+i*.032f,-.6f,size=.4f+.01f*i)
        g.tick(430)
        assertTrue(g.done)
        for ((i,p) in g.items.withIndex()) {
            assertEquals(g.docks[i].scale,p.scale,.0001f)
            assertEquals(g.docks[i].y,p.y,.0001f)
            assertEquals(g.docks[i].x,p.x,.0001f)
            assertTrue(p.scale>.39f)
        }
    }
    @Test fun trayAndClearanceAreInterpolatedInBasketSpace() {
        val poses=Array(2){Array(18){floatArrayOf(0f,0f,0f,0f,0f,0f,1f,1f,1f,1f)}}
        val correction=Array(2){FloatArray(54)}
        correction[1][0]=.08f
        val pile=GiftPile(poses,FloatArray(18){1f},correction,floatArrayOf(.02f,.22f))
        assertEquals(.12f,pile.trayHeight(.5f),.00001f)
        val p=GiftPose(); val anchor=GiftPose()
        anchor.set(0f,0f,0f,0f,.70710677f,0f,.70710677f)
        pile.separate(p,0,.5f,anchor)
        assertEquals(0f,p.x,.00001f)
        assertEquals(-.04f,p.z,.00001f)
    }
    @Test fun rotationRemainsNormalizedAcrossSignFlip() {
        val p=GiftPose()
        p.rotation(0f,0f,0f,1f,0f,0f,0f,-1f,.5f)
        assertEquals(1f,p.qw,0f)
    }
}
