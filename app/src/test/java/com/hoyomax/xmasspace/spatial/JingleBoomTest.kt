package com.hoyomax.xmasspace.spatial

import kotlin.math.*
import org.junit.Test
import org.junit.Assert.*

class JingleBoomTest {
    @Test fun allEighteenKeysMorphTheLiquidInLocalUp() {
        val syrup=NoelSyrup()
        for(i in 0..17){
            val wheel=NoelWheel()
            val a=(i-2)*NoelWheel.STEP
            val step=1f/90
            var prev=-1f
            repeat(121) {
                wheel.touch(step,0f,-sin(a)*.49f,cos(a)*.49f,true,1)
                wheel.tick(step)
                assertEquals(i,wheel.selected)
                assertEquals(NoelWheel.Mode.FILL,wheel.mode)
                val f=max(.022f,wheel.fill)
                syrup.sample(f)
                val weights=syrup.weights
                val top=16f*weights[0]+124f*(1f-weights[0]-weights[1])
                assertEquals(f*124f,top,.0001f)
                if(f in .3f.. .7f)assertTrue(weights[2]+weights[3]>0f)
                assertTrue(top>=prev-.00001f)
                prev=top
            }
            assertTrue(prev>60f)
            wheel.interruptHold()
            assertEquals(0f,wheel.fill,0f)
        }
    }
    @Test fun settledWheelAcceptsEarlySwipe() {
        val m=NoelMotion()
        m.start()
        repeat(200){m.begin(SimFrame.createInputBuffer(true),.011f,GiftPose(),false)}
        assertTrue(m.time<NoelMotion.DESCENT && m.ready)
        for(i in 0..5)m.wheel.touch(.011f,0f,-.008f*i,.56f,true,2)
        assertEquals(NoelWheel.Mode.DRAG,m.wheel.mode)
    }
    @Test fun stationaryBellAndTangentialMotionAreQuiet(){
        val b=BarrelBell()
        val p=GiftPose()
        for(j in 0..359){
            p.x=.012f*sin(j*.1f)
            b.update(p,1f/90)
            assertEquals(0f,b.strike,0f)
        }
        assertTrue(abs(b.swing)+abs(b.sideRate)>.02f)
        p.x=2f;b.update(p,.016f)
        assertEquals(0f,b.swing,0f)
        assertEquals(0,b.stops)
    }
    @Test fun impactReboundsAndHeldPressureCannotChatter(){
        for(fps in listOf(30,60,72,90,120)) {
            val b=BarrelBell()
            repeat(fps){b.step(1f/fps,0f,-9.81f,0f)}
            var bounce=false
            repeat(fps*2){
                b.step(1f/fps,0f,-9.81f,-6f)
                assertTrue(b.inside<=b.limit()+.00001f)
                if(b.strike>0f){
                    assertTrue(b.strike<=.17f)
                    if(b.inwardRate<0f)bounce=true
                }
            }
            assertTrue("fps=$fps",bounce)
            assertEquals(1,b.stops)
        }
    }
    @Test fun everyHoodSharesFlightButOnlyTheWearerGetsAWish(){
        val clips=intArrayOf(2,11,1,6,4)
        val world=VolumeWorld()
        for(id in 1..5)for(worn in listOf(true,false)) {
            val fit=HeadCover.forProp(id)!!
            assertEquals(12+id,fit.key)
            assertEquals(clips[id-1],fit.effect)
            world.clear()
            var sounds=0;var burst=false;var trail=false
            for(k in 0..460) {
                val t=k/90f
                val flight=k<45
                world.begin(t,0f,1.5f,0f,0f)
                val state=if(flight)SimFrame.HAT_FLYING else if(worn)SimFrame.HAT_WORN else SimFrame.HAT_BURST
                world.advance(0,fit.effect,flight,world.isWorn(state),false,true,
                    0f,1.4f,-.6f-min(k,45)*.03f,1f,false)
                val lane=world.lanes[0]
                lane.crest=fit.crest
                if(lane.openWish(fit.key))sounds++
                world.finish()
                if(flight && world.flight.used>0)trail=true
                if(!flight && world.light.used>0)burst=true
                if(k==400)assertEquals(worn,lane.active)
                if(!worn && k>90)assertEquals(0f,HeadCover.releaseScale(t-.5f),.0001f)
            }
            assertFalse(world.lanes[0].active)
            assertTrue(trail)
            assertEquals(worn,burst)
            assertEquals(if(worn)1 else 0,sounds)
        }
        assertNull(HeadCover.forProp(0))
    }
}
