package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test
import kotlin.math.sin

class WinterClockTest {
    @Test fun wearingControlsCalibratedColumn() {
        val c=WinterClock()
        for (k in 0..180) {
            c.tick(6,when { k<40 -> 0; k<120 -> 1; k<180 -> 2; else -> 3 },k/90f)
            c.handSample(true,1.2f,1.5f,-.3f)
            assertEquals(0f,c.temperature,0f)
        }
        var prev=0f
        for (k in 181..600) {
            c.tick(6,3,k/90f)
            assertTrue(c.temperature>=prev)
            if(k==315) assertEquals(18f,36f*c.temperature,.01f)
            if(k>=450) assertEquals(36f,36f*c.temperature,.001f)
            prev=c.temperature
        }
        c.tick(6,0,7f)
        assertEquals(0f,c.temperature,0f)
        c.tick(1,3,7.02f)
        assertEquals(0f,c.temperature,0f)
    }

    @Test fun movementDrivesPulsesAtEachRateAndStopsWithoutHeat() {
        for (hz in listOf(60,72,90,120)) {
            val c=WinterClock()
            var max=0f; var min=2f
            for(k in 0..hz*4) {
                val t=k.toFloat()/hz
                c.tick(6,1,t)
                c.handSample(true,.06f*sin(4f*Math.PI.toFloat()*t.coerceAtMost(3f)),0f,0f)
                if(t>1f && t<3f) { max=maxOf(max,c.temperature); min=minOf(min,c.temperature) }
                assertTrue(c.temperature*36f in 0f..40f)
            }
            assertTrue("rate $hz, max $max min $min",max>.53f && max-min>.27f)
            assertEquals(0f,c.temperature,.002f)
            c.tick(6,2,4.01f)
            assertEquals(0f,c.temperature,0f)
        }
    }

    @Test fun steadyLiftOrTinyNoiseDoesNotHeat() {
        val c=WinterClock()
        for(k in 0..90) {
            c.tick(6,1,k/90f)
            c.handSample(true,if(k%2==0) .00045f else -.00045f,k*.0009f,0f)
            assertEquals(0f,c.temperature,.002f)
        }
    }

    @Test fun variantsAreExactAndCanBeSelected() {
        val out=FloatArray(SimFrame.OUTPUT_SIZE)
        out[SimFrame.OUT_WINTER_IDS]=0xCA9871.toFloat()
        listOf(1,7,8,9,10,12).forEachIndexed { i,id ->
            assertEquals(id,SimFrame.winterId(out,i))
            assertEquals("asset://winter/hat_"+id+".glb",SimFrame.meshUri(SimFrame.meshId(out,i)))
        }
        var page=220
        repeat(6) {
            assertEquals(220+it,page)
            assertTrue(SimFrame.preferredStyleLabelZh(page).contains(SimFrame.WINTER_NAMES[it*2+1]))
            page=SimFrame.nextTray(page)
        }
        assertEquals(-1,page)
        assertEquals(DoubaoAction.SetHatStyle(205),DoubaoCommandRouter.parse("winter_6")!!.action)
    }

    @Test fun emptyLandingWaitsForHeadAndDoesNotJumpInSize() {
        val c=WinterClock()
        for(k in 0..40) c.tick(6,2,k/90f,false)
        assertEquals(1f,c.fitBlend,0f)
        for(k in 41..450) c.tick(6,3,k/90f,false)
        assertEquals(0f,c.temperature,0f)
        assertEquals(1f,c.fitBlend,0f)
        for(k in 451..586) c.tick(6,3,k/90f,true)
        assertEquals(18f,36f*c.temperature,.001f)
        c.tick(6,3,587/90f,false)
        assertEquals(18f,36f*c.temperature,.001f)
        c.tick(6,1,588/90f,true)
        assertEquals(0f,c.temperature,0f)
    }

    @Test fun discreteBurstsAndSequentialBulbs() {
        val c=WinterClock()
        var hits=0
        for(k in 0..180) {
            c.tick(12,1,k/90f)
            if(c.crosses(18)) hits++
        }
        assertEquals(1,hits)
        for(i in 0..14) {
            val t=i*2.8f/15f
            val levels=(0..14).map { c.lightLevel(t,it,15) }
            assertEquals(i,levels.indexOf(levels.maxOrNull()))
            assertEquals(1f,levels[i],.0001f)
            assertTrue(levels[(i+8)%15] > .7f)
            assertTrue(levels.all { it in .045f..1f })
        }
    }
}
