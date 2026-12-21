package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test
import kotlin.math.*

class NoelInteractionTest {
    @Test fun hollyRootsStayOnTheRimAndBladesSettleAfterReversal(){
        for(hz in listOf(30,72,90,120)){
            val sim=NoelSway()
            val rest=sim.leaves.copyOf()
            var a=0f
            var stagger=0f
            var lift=0f
            repeat(hz*2){i->
                val v=if(i<hz)18f else -18f
                a+=v/hz
                sim.step(a,v,1f/hz)
                for(k in sim.leaves.indices){
                    val bend=sim.leaves[k]-rest[k]
                    assertTrue(bend in -.00001f.. .21501f)
                    lift=max(lift,bend)
                    if(k%3!=2)stagger=max(stagger,abs(sim.leaves[k]-sim.leaves[k+1]))
                }
            }
            assertTrue(stagger>.03f && lift>.12f)
            repeat(4*hz){sim.step(a,0f,1f/hz)}
            for(k in rest.indices)
                assertEquals(.022f+.017f*cos(a+rest[k]),sim.leaves[k]-rest[k],.0002f)
        }
    }

    @Test fun closingBeforeArrivalStillCatchesClockBells() {
        val pick=GiftPickup()
        val dt=1f/90
        val clock=GiftPose().apply {set(0f,1.18f,-.45f,size=1.2f)}
        val tips=GiftPose()
        val r=.1195f
        pick.step(dt,true,.064f,false,false)
        pick.step(dt,true,.018f,false,false)
        assertTrue(pick.canPull)
        repeat(45){pick.step(dt,true,.019f,false,false)}
        assertTrue(pick.pinched)
        assertFalse(pick.canPull)
        for(side in -1..1){
            tips.set(side*.08f,clock.y+.148f,clock.z)
            assertTrue(pick.touches(14,tips,clock,r))
            assertFalse(pick.touches(15,tips,clock,r))
        }
        tips.x=.3f
        assertFalse(pick.touches(14,tips,clock,r))
    }
    @Test fun dropoutToleranceAndRegrab() {
        val pick=GiftPickup()
        val dt=1f/90
        pick.step(dt,true,.02f,false,false)
        repeat(4){pick.step(dt,false,0f,true,false)}
        assertTrue(pick.pinched)
        pick.step(dt,true,.031f,true,false)
        assertTrue(pick.pinched)
        pick.step(dt,true,.048f,true,false)
        assertFalse(pick.pinched)
        pick.step(dt,true,.021f,false,false)
        assertTrue(pick.pinched && pick.canPull)
        repeat(10){pick.step(dt,false,0f,true,false)}
        assertFalse(pick.pinched)
        pick.step(dt,true,.021f,false,false)
        pick.step(dt,false,0f,true,true)
        assertFalse(pick.pinched)
    }
    @Test fun realPalmCoincidesWithGripWhileAiming() {
        val stage=GiftPose()
        val offset=GiftPose()
        val centre=GiftPose()
        for(i in -8..8){
            val theta=i*.18f
            stage.set(.18f,1.34f,-.43f,0f,sin(theta),0f,cos(theta),1.18f)
            SideGrip.align(stage,offset)
            centre.set(SideGrip.X,SideGrip.Y,SideGrip.Z)
            centre.parent(stage)
            assertEquals(.18f,centre.x,.0001f)
            assertEquals(1.34f,centre.y,.0001f)
            assertEquals(-.43f,centre.z,.0001f)
            if(i==-4)assertTrue(stage.x>centre.x+.14f)
        }
    }
    @Test fun pinchingStartAndSnappingDoNotRestartDescent(){
        val motion=NoelMotion()
        val input=SimFrame.createInputBuffer(true)
        val eye=GiftPose()
        motion.start()
        motion.begin(input,.028f,eye,false)
        motion.start()
        assertEquals(.028f,motion.time,.0001f)
        assertFalse(motion.ready)
    }
}
