package com.hoyomax.xmasspace.spatial

import kotlin.math.*
import org.junit.Test
import org.junit.Assert.*

class NoelFootlightTest {
    @Test fun beamsIntersectGroundThroughBothDirectionsAndBraking() {
        val p=NoelFootlight()
        for(i in 0..3)for(height in listOf(.75f,1.05f,1.3f,1.56f)) {
            assertTrue(p.project(i,height,0f,0f))
            val bx=p.x;val bz=p.z
            assertTrue(if(i<2)bx<-.357f else bx>.357f)
            assertTrue(if(i%2==0)bz>.285f else bz<-.285f)
            for(sign in listOf(-1f,1f)) {
                assertTrue(p.project(i,height,.22f*sign,.22f*sign))
                assertTrue(sign*(p.x-bx)>0)
                assertTrue(sign*(p.z-bz)<0)
                assertEquals(.004f,height+p.y,.00001f)
                assertTrue(p.size in .94f..1.12f)
            }
        }
    }

    @Test fun noFloorNoProjectedLight() {
        val p=NoelFootlight()
        for(y in listOf(-.2f,Float.NaN,Float.POSITIVE_INFINITY,.61f,2f)) {
            assertFalse(p.project(0,y,0f,0f))
            assertEquals(0f,NoelFootlight.fade(y),.0001f)
        }
        assertEquals(1f,NoelFootlight.fade(1.16f),.001f)
    }
}
