package com.hoyomax.xmasspace.spatial

import org.junit.Test
import org.junit.Assert.*

class BreechButtonTest {
    private val b=BreechButton()
    private val none=BreechButton.Action.NONE
    private fun step(ms:Int,d:Float=.015f,tracked:Boolean=true,start:Boolean=true)=
        b.step(ms*1_000_000L,tracked,d,start)

    @Test fun noRoundLeavesUntilLiftAndOneLiftFiresOnce(){
        for(ms in listOf(10,85,290,500,2980)){
            val c=BreechButton()
            assertEquals(BreechButton.Action.DOWN,c.step(0,true,.029f,true))
            for(i in 1 until ms)assertEquals(none,c.step(i*1000000L,true,.046f,true))
            assertEquals(BreechButton.Action.FIRE,c.step(ms*1000000L,true,.064f,true))
            assertEquals(none,c.step(ms*1000000L+1,true,.064f,true))
        }
    }
    @Test fun chargeNeverFiresAndNeedsALiftToRearm(){
        for(hz in listOf(15,30,60,72,90,120)){
            val c=BreechButton()
            for(i in 0..hz*7){
                val expected=when(i){0->BreechButton.Action.DOWN;3*hz->BreechButton.Action.RESET;else->none}
                assertEquals(expected,c.step(i*1000000000L/hz,true,if(i==0).031f else .050f,i==0))
            }
            assertEquals(none,c.step(7100000000L,true,.060f,true))
            assertFalse(c.captured)
            assertEquals(BreechButton.Action.DOWN,c.step(7200000000L,true,.010f,true))
        }
    }
    @Test fun lostSamplesNeverEqualALiftOrAdvanceCharge(){
        step(0)
        for(i in 1..29)step(i*100)
        assertEquals(none,step(2950,tracked=false))
        assertEquals(none,step(2980))
        assertEquals(none,step(3000))
        assertEquals(BreechButton.Action.RESET,step(3080))
        step(3120,.1f)
        step(3150)
        assertEquals(none,step(3170,Float.NaN))
        assertEquals(none,step(3190,.07f))
        assertFalse(b.captured)
    }
    @Test fun interruptionAndLargeGapsRequireANewPress(){
        step(0)
        b.interrupt()
        assertEquals(none,step(3200))
        assertEquals(none,step(3220,.1f))
        assertEquals(BreechButton.Action.DOWN,step(3240))
        assertEquals(none,step(6500,.10f))
        assertFalse(b.captured)
        assertEquals(none,step(6600,start=false))
    }
    @Test fun missingRightHandMustReleaseTheWheelEvenIfTheFingerNeverLifted(){
        step(0)
        step(40,tracked=false)
        step(115,tracked=false)
        assertTrue(b.wheelEnabled(false,false))
        assertEquals(none,step(200))
        assertEquals(none,step(215,.09f))
        assertEquals(BreechButton.Action.DOWN,step(222))
    }
    @Test fun chamberIsIndependentOfScrollAndNoHandCanDriveBothAtOnce(){
        assertFalse(b.wheelEnabled(true,false))
        assertTrue(b.wheelEnabled(false,false))
        step(0)
        assertFalse(b.wheelEnabled(false,false))
        assertEquals(BreechButton.Action.FIRE,step(70,.1f))
        assertFalse(b.wheelEnabled(false,true))
        assertTrue(b.wheelEnabled(false,false))
        val wheel=NoelWheel()
        wheel.consume()
        wheel.touch(.011f,0f,.99f,.56f,true,2)
        for(i in 0..5)wheel.touch(.011f,0f,-.008f*i,.56f,b.wheelEnabled(false,false),2)
        assertEquals(NoelWheel.Mode.DRAG,wheel.mode)
    }
}
