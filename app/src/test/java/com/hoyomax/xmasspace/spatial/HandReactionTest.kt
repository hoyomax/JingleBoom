package com.hoyomax.xmasspace.spatial

import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.junit.Assert.*
import org.junit.Test
import kotlin.math.abs

class HandReactionTest {
    @Test fun looksTowardContactAndReturnsToNeutral() {
        val c=WinterClock()
        val r=HandReaction()
        var n=0
        fun sample(state: Int, d: Float, x: Float, y: Float) {
            repeat(60) {
                c.tick(7,state,n++/90f)
                r.step(c,d,x,y)
                assertTrue(abs(r.horizontal)+abs(r.vertical) <= 1.00001f)
            }
        }
        sample(0,.55f,.2f,.1f)
        assertEquals(0f,r.horizontal,0f)
        assertEquals(0f,r.fear,0f)
        sample(0,.15f,.2f,.1f)
        val medium=r.fear
        assertTrue(medium in .1f.. .9f)
        sample(0,.02f,.2f,.1f)
        assertTrue(r.fear>medium)
        sample(1,0f,-.35f,.09f)
        val look=r.weights(List(10){0f},intArrayOf(6,7,8,9))
        assertTrue(look[6]>0 && look[7]==0f && look[8]>0 && look[9]==0f)
        assertEquals(1f,look.sum(),.001f)
        for (key in 0..5) {
            val blink=List(10){ if(it==key) 1f else 0f }
            val combined=r.weights(blink,intArrayOf(6,7,8,9))
            assertEquals(1f,combined[key],0f)
            assertEquals(look.takeLast(4),combined.takeLast(4))
        }
        sample(2,0f,-.35f,.09f)
        assertEquals(0f,r.horizontal,.001f)
        assertEquals(0f,r.fear,.001f)
    }
    @Test fun findsDifferentPartsOfSurfaceInModelSpace() {
        val bytes=ByteBuffer.allocate(13*4+3*44).order(ByteOrder.LITTLE_ENDIAN)
        bytes.putInt(3)
        repeat(12) { bytes.putInt(it-1) }
        for (pt in listOf(floatArrayOf(-.12f,0f,0f),floatArrayOf(.12f,0f,0f),floatArrayOf(0f,.25f,0f))) {
            for(v in pt) bytes.putFloat(v)
            repeat(8) { bytes.putFloat(0f) }
        }
        bytes.rewind()
        val surface=GripSurface(bytes)
        assertEquals(0,surface.nearest(-.111f,.002f,0f))
        assertEquals(11,surface.nearest(.116f,.005f,0f))
        assertEquals(22,surface.nearest(.013f,.26f,0f))
    }
}
