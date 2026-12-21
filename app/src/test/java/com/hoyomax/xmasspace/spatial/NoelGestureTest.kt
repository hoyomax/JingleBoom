package com.hoyomax.xmasspace.spatial

import kotlin.math.*
import org.junit.Assert.*
import org.junit.Test

class NoelGestureTest {
    @Test fun distinguishFingerPosesAtAnyYaw() {
        val hand=FloatArray(36)
        val sensor=NoelFingers()
        for(i in 0..8)for(mask in 0..15) {
            val a=i*.76f
            fun set(k:Int,x:Float,z:Float) {
                hand[k]=1.2f+cos(a)*x+sin(a)*z
                hand[k+1]=1.4f
                hand[k+2]=-.7f+cos(a)*z-sin(a)*x
            }
            set(18,0f,0f);set(24,-.021f,.090f);set(21,0f,.096f);set(27,.040f,.074f)
            set(1,-.08f,.125f)
            set(4,-.026f,if(mask and 1!=0).167f else .068f)
            set(7,0f,if(mask and 2!=0).178f else .064f)
            set(30,.022f,if(mask and 4!=0).153f else .066f)
            set(33,.047f,if(mask and 8!=0).125f else .053f)
            val count=Integer.bitCount(mask)
            assertEquals(if(count>1 || mask==1)count else 0,sensor.sample(hand,true))
            if(mask==1)assertEquals(4,sensor.tip)
            assertEquals(0,sensor.sample(hand,false))
        }
    }
    @Test fun deepIndexDriftKeepsOneKeyAndNeverTurns() {
        for(hz in listOf(30,60,72,90,120))for(initial in listOf(.012f,.18f)) {
            val w=NoelWheel()
            val dt=1f/hz
            repeat(hz*2) {i->
                val depth=if(i==0)initial else .145f+.068f*sin(i*dt*6f)
                w.touch(dt,.012f,.069f*sin(i*dt*5f),NoelWheel.FACE-depth,true,1)
                w.tick(dt)
                if(i==hz)assertTrue(w.fill in .65f.. .69f)
                assertEquals(0f,w.phase,0f);assertEquals(2,w.selected)
            }
            assertEquals(1,w.issue)
        }
    }
    @Test fun multiFingerRestDoesNotPressAndIndexDriftDoesNotScroll() {
        for(n in 2..4) {
            val w=NoelWheel()
            val dt=1f/90
            repeat(200){w.touch(dt,0f,0f,.44f,true,n);w.tick(dt)}
            assertEquals(0f,w.fill,0f);assertEquals(0,w.issue)
            w.touch(dt,0f,0f,.73f,true,n)
            repeat(60){w.touch(dt,0f,.0009f*it,.49f,true,1);w.tick(dt)}
            assertTrue(w.fill>0f)
            repeat(60){w.touch(dt,0f,-.002f*it,.49f,true,n);w.tick(dt)}
            assertEquals(0f,w.phase,0f);assertEquals(0f,w.fill,0f)
            assertEquals(0,w.issue)
        }
    }
    @Test fun scrollIsMonotonicWithRepeatedSkeletonFrames() {
        for(hz in listOf(30,60,72,90,120))for(sign in listOf(1f,-1f)) {
            val w=NoelWheel()
            val dt=1f/hz
            repeat(hz/2) {
                val a=sign*.035f*(it*30/hz)
                val old=w.phase
                w.touch(dt,0f,-.49f*sin(a),.49f*cos(a),true,2)
                w.tick(dt)
                assertTrue((w.phase-old)*sign>=0f)
                assertEquals(0f,w.fill,0f)
            }
            assertEquals(NoelWheel.Mode.DRAG,w.mode)
            w.touch(dt,0f,0f,.71f,true,2)
            assertEquals(NoelWheel.Mode.COAST,w.mode)
            assertTrue(w.velocity*sign>0f)
        }
    }
    @Test fun oneUncertainFrameFreezesTheJellyWithoutLosingIt() {
        val w=NoelWheel()
        val dt=1f/90
        repeat(60){w.touch(dt,0f,0f,.44f,true,1);w.tick(dt)}
        val level=w.fill
        assertTrue(level>.4f)
        for(n in listOf(2,0,2)) {
            w.touch(dt,0f,.02f,.44f,true,n);w.tick(dt)
            assertEquals(level,w.fill,0f)
        }
        w.touch(dt,0f,.025f,.44f,true,1)
        assertTrue(w.fill>level)
        w.touch(dt,0f,0f,.44f,false,0)
        assertEquals(0f,w.fill,0f)
        assertEquals(0f,w.phase,0f)
    }
    @Test fun motionRoutesIndexAndTwoFingerHandsToDifferentActions() {
        val m=NoelMotion()
        val p=SimFrame.createInputBuffer(true)
        val dt=1f/90
        m.skip();m.begin(p,dt,GiftPose(),false)
        val pos=GiftPose()
        fun sample(y:Float,z:Float,open:Boolean) {
            fun joint(i:Int,x:Float,depth:Float) {
                pos.set(x,y,z+depth)
                pos.parent(m.pose)
                p[i]=pos.x;p[i+1]=pos.y;p[i+2]=pos.z
            }
            p[0]=1f
            joint(1,-.06f,.06f);joint(18,.019f,.175f)
            joint(21,.023f,.075f);joint(24,0f,.08f);joint(27,.061f,.092f)
            joint(4,0f,0f);joint(7,.024f,if(open)-.002f else .12f)
            joint(30,.040f,.128f);joint(33,.055f,.128f)
            m.drive(p,dt,true)
        }
        sample(0f,.71f,false)
        repeat(65){sample(.001f*it,.438f,false)}
        assertTrue(m.wheel.fill>.4f)
        assertEquals(0f,m.wheel.phase,0f)
        sample(0f,.71f,false)
        repeat(22){sample(-.006f*it,.50f,true)}
        assertEquals(NoelWheel.Mode.DRAG,m.wheel.mode)
        sample(-.13f,.71f,true)
        assertEquals(NoelWheel.Mode.COAST,m.wheel.mode)
        assertEquals(0,m.wheel.issue)
    }
    @Test fun cachedOrnamentsOnlySkipSubThresholdChanges() {
        val h=NoelSway();val cache=NoelPoseCache()
        val w=NoelWheel();val dt=1f/90
        repeat(91){w.wind(it*2f*PI.toFloat()/90)}
        w.releaseCrank()
        var total=0;var writes=0
        while(w.mode==NoelWheel.Mode.COAST) {
            w.tick(dt)
            val a=w.phase*NoelWheel.STEP
            if(h.step(a,w.velocity*NoelWheel.STEP,dt,w.winAge)) {
                // The shipped rig has a bell on every other hanger.
                total+=234
                cache.submit(h,a){kind,j,_,_->
                    if(kind!=4 || j%2==0)writes+=if(kind==0)2 else 1
                }
            }
        }
        println("Noel 7-turn 90 Hz ornament writes: $writes of $total")
        assertTrue(writes in 1 until (total*4/5))
        cache.reset()
        assertTrue(cache.changed(0,0f));assertFalse(cache.changed(0,.009f))
        assertTrue(cache.changed(0,.011f));assertTrue(cache.changed(97,0f))
        assertFalse(cache.changed(97,0f,.004f));assertTrue(cache.changed(97,0f,.006f))
    }
}
