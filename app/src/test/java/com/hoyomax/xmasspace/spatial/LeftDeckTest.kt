package com.hoyomax.xmasspace.spatial

import org.junit.Test
import org.junit.Assert.*

class LeftDeckTest {
    @Test fun rackInertiaReversalAndIndependentBrake() {
        val a=RackSpin();val b=RackSpin()
        repeat(18){a.slide(.01f,1f/90);a.step(1f/90);b.slide(-.008f,1f/90);b.step(1f/90)}
        val old=a.phase
        repeat(5){a.step(1f/90)}
        assertTrue(a.phase>old)
        repeat(25){a.slide(-.014f,1f/90);a.step(1f/90)}
        assertTrue(a.speed<0)
        val stop=a.phase;val free=b.phase
        a.stop()
        repeat(25){a.slide(.013f,1f/90);a.step(1f/90);b.step(1f/90)}
        assertEquals(stop,a.phase,0f);assertEquals(0f,a.speed,0f)
        assertTrue(b.phase<free)
    }
    @Test fun enlargedStandbysDoNotEnlargeSelection(){
        assertEquals(.081f*1.48f,PayloadLayout.size(0f),.00001f)
        for(i in 1..5)assertEquals(3.5f,PayloadLayout.size(i.toFloat())/.081f,.00001f)
        assertEquals(PayloadLayout.size(0f),PayloadLayout.size(5.9999f),.00001f)
    }
    @Test fun twoSecondsAreCountedAfterRecoil() {
        assertEquals(139f,BreechClock.frame(0f),.00001f)
        repeat(180) {assertEquals(192f,BreechClock.frame(BreechClock.RECOIL+it/90f),.00001f)}
        assertEquals(30f,BreechClock.frame(BreechClock.OPEN),.0001f)
        assertEquals(43.5f,BreechClock.frame(BreechClock.OPEN+.25f),.0001f)
        assertEquals(57f,BreechClock.frame(BreechClock.READY),.0001f)
    }
    @Test fun requiresPalmTowardRestingGunAndAllFiveFingers() {
        val m=MagneticMount(Array(180){floatArrayOf(0f,0f,-1f,0f,0f,0f,1f)})
        val d=FloatArray(128)
        val h=SimFrame.IN_RIGHT_HAND
        fun point(k:Int,x:Float,y:Float){d[h+k]=x;d[h+k+1]=y}
        d[h]=1f;point(1,-.095f,.095f);point(4,-.049f,.173f);point(7,0f,.19f)
        point(30,.037f,.17f);point(33,.065f,.148f)
        point(18,0f,0f);point(21,0f,.09f);point(24,-.035f,.093f);point(27,.035f,.07f)
        point(14,0f,.044f)
        val floor=GiftPose();val arm=GiftPose().apply{set(.23f,-.01f,-.46f)}
        val p=GiftPose()
        fun step()=m.step(d,floor,0f,1f/90f,arm,p)
        repeat(140){step()};assertFalse(m.armed);assertFalse(m.drawing)
        d.copyInto(d,SimFrame.IN_LEFT_HAND,h,h+36)
        d[h]=0f
        repeat(55){step()};assertTrue(m.armed);assertFalse(m.drawing)
        assertEquals(MagneticMount.FLOOR_SCALE,p.scale,.0001f)
        d[h]=1f
        d[SimFrame.IN_INTERRUPTED]=1f
        repeat(24){step()};assertFalse(m.drawing)
        d[SimFrame.IN_INTERRUPTED]=0f
        point(33,.01f,.04f)
        repeat(30){step()};assertTrue(m.armed);assertFalse(m.drawing)
        point(33,.065f,.148f);point(24,.035f,.093f);point(27,-.035f,.07f)
        repeat(30){step()};assertFalse(m.drawing)
        point(24,-.035f,.093f);point(27,.035f,.07f)
        repeat(14){step()};assertTrue(m.drawing);assertFalse(m.mounted)
        repeat(89){step()};assertTrue(m.mounted)
        assertEquals(arm.x,p.x,.0002f);assertEquals(arm.z,p.z,.0002f)
    }

    @Test fun fullSizeUntilEnteringThenSeatBeforeConcealedBore(){
        val width=.3f
        fun size(t:Float)=ChamberSize.scale(1.1f,width,1.18f,.19f,t)*width
        assertEquals(.33f,size(0f),.0001f)
        assertTrue(size(.06f)>.28f)
        assertEquals(.168f*1.18f,size(.41f),.0001f)
        assertEquals(size(.41f),size(.64f),.0001f)
        assertEquals(.19f*width*1.18f,size(.845f),.0001f)
        for(i in 1..80)assertTrue(size(i/90f)<=size((i-1)/90f)+1e-6f)
    }

    @Test fun stageRackDoesNotFollowHead() {
        val anchor=RackAnchor()
        anchor.sample(.2f,1.45f,.1f,0f,true,false)
        anchor.sample(1f,1.25f,.6f,.43f,true,false)
        assertEquals(.2f,anchor.pose.x,1e-6f);assertEquals(1.45f,anchor.pose.y,1e-6f)
        assertEquals(0f,anchor.pose.qy,1e-6f)
        anchor.sample(1f,1.25f,.6f,.43f,true,true)
        assertEquals(1f,anchor.pose.x,1e-6f)
    }
    @Test fun barrelUsesBoreCentreWithoutChangingGaze(){
        val inFrame=FloatArray(128)
        val barrel=GiftPose().apply{set(0f,1f,0f,0f,-.70710678f,0f,.70710678f)}
        val p=GiftPose()
        LauncherAim.bore(p,barrel)
        inFrame[SimFrame.IN_GAZE_DY]=-1f
        LauncherAim.fire(inFrame,p,true,2)
        val i=SimFrame.IN_LAUNCH_RAY
        assertEquals(1f,inFrame[i+1],1e-5f)
        assertEquals(-.4015593f,inFrame[i+2],1e-5f)
        assertEquals(-1f,inFrame[i+5],1e-5f)
        assertEquals(-1f,inFrame[SimFrame.IN_GAZE_DY],1e-6f)
        assertEquals(SimFrame.CMD_FIRE_HAT,inFrame[SimFrame.IN_COMMAND].toInt())
    }
    @Test fun aimRejectsJitterButFollowsRaisingArm(){
        val a=LauncherAim()
        var peak=0f
        for(i in 0 until 180){
            val e=if(i%2==0).025f else -.025f
            a.update(1f/90f,e*.1f,1f,0f,e,0f,-1f,1.18f)
            if(i>90)peak=maxOf(peak,kotlin.math.abs(a.dx))
        }
        assertTrue(peak<.008f)
        repeat(24){a.update(1f/90f,0f,1f,0f,0f,.8f,-.6f,1.18f)}
        assertTrue(a.dy>.75f && a.dz<-.55f)
    }
}
