package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test

class RightArmTest {
    private val k=SimFrame.IN_RIGHT_HAND
    private val input=SimFrame.createInputBuffer(true)
    private val arm=RightArm()
    private val dt=1f/90
    private fun hand(x:Float=0f,side:Boolean=false) {
        input[k]=1f
        for(i in intArrayOf(14,18,21,24,27)){
            val d=when(i){18->0f;14->.04f;else->.08f}
            input[k+i]=x+if(side)d else 0f
            input[k+i+1]=1.2f
            input[k+i+2]=-.4f-if(side)0f else d
        }
    }
    @Test fun leftCrossingAndRightFingertipsDoNotMoveTheBore(){
        hand()
        for(i in 0..180){
            for(j in 0 until k)input[j]=i*.04f-j
            for(j in 1..9)input[k+j]=i*.002f
            assertTrue(arm.step(input,dt))
            assertEquals("rightWrist",arm.source)
            assertEquals(-1f,arm.aim.dz,.00001f)
            assertEquals(0f,arm.aim.px,.00001f)
        }
    }
    @Test fun bodyControlsDirectionEvenWhenWristBendsAndStampStalls(){
        hand()
        repeat(30){
            arm.observe(it.toLong(),0f,1.2f,-.14f,0f,1.2f,-.4f)
            assertTrue(arm.step(input,dt))
        }
        hand(side=true)
        repeat(26){
            arm.observe(29,0f,1.2f,-.14f,0f,1.2f,-.4f)
            assertTrue(arm.step(input,dt))
            assertEquals("rightForearm",arm.source)
            assertEquals(-1f,arm.aim.dz,.00001f)
        }
        repeat(130){assertTrue(arm.step(input,dt))}
        assertEquals("rightWrist",arm.source)
        assertTrue(arm.aim.dx>.99f)
    }
    @Test fun isolatedWristJumpAndOcclusionHoldThenTimeOut(){
        hand()
        assertTrue(arm.step(input,dt))
        hand(x=.39f,side=true)
        assertTrue(arm.step(input,dt))
        assertEquals(0f,arm.aim.px,0f)
        assertEquals(-1f,arm.aim.dz,0f)
        input[k]=0f
        repeat(9){assertTrue(arm.step(input,dt))}
        hand()
        assertTrue(arm.step(input,dt))
        input[k]=0f
        repeat(22){arm.step(input,dt)}
        assertFalse(arm.step(input,dt))
        assertEquals("none",arm.source)
    }
    @Test fun sameFrameElbowAndWristDriveTheBoreWithoutUsingLeftHand(){
        hand()
        repeat(75){
            arm.observe(it.toLong(),-.14f,1.2f,-.2f,0f,1.2f,-.4f)
            assertTrue(arm.step(input,dt))
        }
        assertEquals("rightForearm",arm.source)
        assertEquals(.57346f,arm.aim.dx,.007f)
        arm.observe(200,.35f,1.2f,-.2f,.36f,1.2f,-.4f)
        assertTrue(arm.step(input,dt))
        assertEquals(.57346f,arm.aim.dx,.007f)
    }
}
