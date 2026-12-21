package com.hoyomax.xmasspace.spatial

import kotlin.math.*
import org.junit.Assert.*
import org.junit.Test

class GiftSparklesTest {
    private val w = VolumeWorld()

    private fun draw(t: Float, viewer: Float=0f, rim: Float=.72f) {
        w.begin(5f,viewer,1.7f,0f,0f)
        w.finish()
        w.drawOpening(t,.4f,.19f,-2.5f,rim)
    }

    @Test fun quietBeforeImpactAfterFadeAndWhenNotRequested() {
        for (t in floatArrayOf(-1f,-.001f,0f,1.8f,1.801f,8f,Float.NaN,Float.POSITIVE_INFINITY)) {
            draw(t)
            assertEquals(0,w.solid.used+w.light.used)
        }
        draw(.24f)
        assertTrue(w.solid.used>0 && w.light.used>0)
        assertTrue(w.lanes.none { it.active || it.flying })
        w.begin(5f,0f,1.7f,0f,0f)
        w.finish()
        assertEquals(0,w.solid.used+w.light.used)
        draw(.25f,rim=Float.NaN)
        assertEquals(0,w.solid.used+w.light.used)
    }

    @Test fun basketScaleAndTwoDistinctWaves() {
        for (time in floatArrayOf(.135f,.67f,1.24f)) {
            draw(time)
            assertTrue(w.solid.used>0 && w.light.used>0)
            var front=false
            var back=false
            for (k in 0 until w.solid.used step 4) {
                val x=Float.fromBits(w.solid.packed[k])-.4f
                val y=Float.fromBits(w.solid.packed[k+1])-.19f
                val z=Float.fromBits(w.solid.packed[k+2])+2.5f
                assertTrue(hypot(x,z) in .755f..1.14f)
                if (time<.14f) assertTrue(y in 0f.. .245f)
                else assertTrue(y in .69f..1.08f)
                front=front || z>.17f
                back=back || z<-.17f
            }
            assertTrue(front && back)
        }
    }

    @Test fun stageFootprintIsIndependentOfViewerAndRimTracksBasket() {
        fun centres(viewer: Float,rim: Float): List<Float> {
            draw(.855f,viewer,rim)
            val v=w.solid.packed
            val points=ArrayList<Float>()
            // An octahedron has 8 triangles. Opposite apices recover its world centre.
            for (k in 0 until w.solid.used step 96) {
                for (c in 0..2) points.add(.5f*(Float.fromBits(v[k+c])+Float.fromBits(v[k+c+12])))
            }
            return points
        }
        val a=centres(-1.7f,.66f)
        val b=centres(2.6f,.83f)
        assertTrue(a.size>6)
        assertEquals(a.size,b.size)
        for (j in a.indices) assertEquals(if (j%3==1) .17f else 0f,b[j]-a[j],.00001f)
    }

    @Test fun sweepReportsPeakAndChecksAllVertices() {
        var peakSolid=0; var peakLight=0; var peakTotal=0; var peakAt=0; var last=0
        for (ms in 0..1800) {
            draw(ms*.001f)
            for (b in arrayOf(w.solid,w.light)) {
                assertEquals(0,b.dropped)
                assertEquals(0,b.used%96)
                for (i in 0 until b.used step 4) for (c in 0..2) assertTrue(Float.fromBits(b.packed[i+c]).isFinite())
            }
            val base=w.solid.used/12
            val glow=w.light.used/12
            peakSolid=max(peakSolid,base)
            peakLight=max(peakLight,glow)
            if (base+glow>peakTotal) { peakTotal=base+glow;peakAt=ms }
            if (base+glow>0) last=ms
        }
        println("BASKET solid=$peakSolid glow=$peakLight total=$peakTotal peakMs=$peakAt lastMs=$last")
        assertTrue(peakTotal in 80..400)
        assertTrue(last in 1500..1799)
    }

    @Test fun sixHatsAndFourImpactsRetainTheirGeometryDuringOpening() {
        for (frame in 0..180) {
            val t=frame/90f
            w.begin(t,0f,1.64f,0f,0f)
            for (i in 0..9) {
                val key=if (i<6) i else 8+i
                w.advance(i,key,frame<22,frame>=22,false,true,.24f*(i-4),1.44f,-1.5f-t,1f,false)
            }
            w.finish()
            val n=w.solid.used
            val m=w.light.used
            val before=w.solid.packed.copyOf(n)
            w.drawOpening(t,0f,0f,-2.4f,.73f)
            assertTrue(w.solid.used>=n && w.light.used>=m)
            assertArrayEquals(before,w.solid.packed.copyOf(n))
            assertEquals(0,w.solid.dropped+w.light.dropped)
        }
    }

    @Test fun titleAndGlintsShareLoweredScaledAnchor() {
        val a=w.lanes[0]
        w.heights[0]=.35f
        for (size in floatArrayOf(.7f,1f,1.32f)) {
            for (eye in floatArrayOf(1.1f,1.6f,2.05f)) {
                w.begin(1f,0f,eye,0f,0f)
                w.advance(0,0,false,true,false,true,0f,1.6f,-1.7f,size,false)
                val old=(.35f+.166f+.125f*max(0f,(1.6f-eye)/1.7f))*size
                if (eye<=1.6f) assertEquals(.166f*size,old-w.titleLift(a),.00001f)
                else assertTrue(w.titleLift(a)>.35f*size)
                assertEquals(0f,w.titleLift(w.lanes[10]),0f)
            }
        }
        a.size=1f
        a.start=0f
        w.begin(2.37f,0f,1.6f,0f,0f)
        w.advance(0,0,false,true,false,true,0f,1.6f,-1.7f,1f,false)
        w.finish()
        assertTrue(w.solid.used>0 && w.light.used>0)
        for (i in 1 until w.solid.used step 4) {
            val relative=Float.fromBits(w.solid.packed[i])-1.6f-w.titleLift(a)
            assertTrue(relative in -.14f.. .14f)
        }
    }

    @Test fun allTwelveStylesKeepIndividualOffsetsAndSafeTilt() {
        val a=w.lanes[0]
        for (i in 0..11) {
            w.heights[i]=.196f+.015f*i
            w.begin(1f,0f,1.6f,0f,0f)
            w.advance(0,i,false,true,false,true,0f,1.6f,-1.7f,1f,false)
            val neutral=w.titleLift(a)
            assertTrue(w.heights[i]+.166f-neutral in .1659f.. .1781f)
            for (eye in floatArrayOf(.35f,2.35f)) {
                w.begin(1.5f,0f,eye,0f,0f)
                assertTrue(w.titleLift(a)>neutral)
            }
        }
    }
}
