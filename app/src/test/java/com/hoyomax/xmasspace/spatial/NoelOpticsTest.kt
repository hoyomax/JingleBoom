package com.hoyomax.xmasspace.spatial

import kotlin.math.*
import org.junit.Test
import org.junit.Assert.*

class NoelOpticsTest {
    @Test fun lensesStayInsideTheFacetedInnerWallEvenAtTheCorners() {
        val u=(NoelOptics.PLANE-.03577f)/(.05205f-.03577f)
        val r=.0152f+u*(.0128f-.0152f)
        val half=.0745f+u*(.06745f-.0745f)
        for(d in NoelOptics.cells)for(a in listOf(-d.radius,d.radius))for(b in listOf(-d.radius,d.radius)){
            val x=abs(d.x+d.tx*a-d.ty*b)
            val y=abs(d.y+d.ty*a+d.tx*b)
            assertTrue(x<half && y<half)
            for(j in 0..3){
                val t=(j+.5)*PI/8
                assertTrue((x-half+r)*cos(t)+(y-half+r)*sin(t)<r*cos(PI/16))
            }
        }
    }
    @Test fun oneBrightHeadWrapsWithoutASeamOrBlackout() {
        for(p in 0 until 36)for(i in 0 until 36){
            val now=NoelOptics.light(p,i)
            assertTrue(now in .04f..1f)
            assertEquals(i==p,now==1f)
            assertEquals(now,NoelOptics.light((p+1)%36,(i+1)%36),1e-6f)
            assertTrue(abs(now-NoelOptics.light((p+1)%36,i))<.4f)
        }
        val clock=NoelOptics()
        for(i in 0..241)clock.step(i*.01f,0f,0f)
        assertEquals(0,clock.frame(2,-1f))
        for(i in 0..35)assertEquals(1f,NoelOptics.light(clock.frame(2,.06f),i),0f)
        assertTrue(clock.frame(2,.45f)<36)
    }
    @Test fun winningWaveWrapsBothWaysAndReturnsToRunningLights() {
        val clock=NoelOptics()
        for(key in 0..17) {
            for(i in 0..17)assertEquals(clock.frame(i,-1f),clock.frame(i,-1f,key))
            for(hop in 0..8)for(k in 0..80){
                val t=k*.01f
                val a=(key-hop).mod(18);val b=(key+hop).mod(18)
                val frame=clock.frame(a,t,key)
                assertTrue(frame in 0 until NoelOptics.FRAMES)
                if(hop>3 || t>.72f || t<hop*.080f)assertEquals(clock.frame(a,-1f),frame)
                if(NoelOptics.gold(frame))assertEquals(frame,clock.frame(b,t,key))
                if(hop<=3 && t-hop*.080f in .11f.. .14f)assertTrue(NoelOptics.gold(frame))
            }
        }
    }
    @Test fun cancelledAndExactlyFullHoldsNeverAwardAWin() {
        val w=NoelWheel()
        val g=GoldDust()
        val p=GiftPose()
        val dt=1f/90f
        var time=0f
        fun press(held:Boolean) {
            w.touch(dt,0f,0f,if(held).581f else .73f,true)
            w.tick(dt);time+=dt
            g.press(time,w.mode==NoelWheel.Mode.FILL,p,0f,NoelWheel.KEY_RADIUS,w.winAge)
            g.draw(time,0f)
        }
        repeat(136){press(true)}
        assertEquals(1f,w.fill,.000001f)
        assertEquals(-1f,w.winAge,0f)
        assertEquals(0,g.batch.used)
        press(false)
        repeat(60){press(false);assertEquals(0,g.batch.used)}
        repeat(137){press(true)}
        assertEquals(1,w.issue)
        repeat(19){press(true)}
        assertTrue(g.batch.used>0)
        repeat(90){press(false)}
        assertEquals(0,g.batch.used);assertEquals(1,w.issue)
    }
    @Test fun reflectionsStayOnTheMovingDrumAndYieldSpaceToTheMuzzle() {
        for(shot in listOf(false,true)) {
            val g=GoldDust()
            val p=GiftPose()
            if(shot)g.fire(.11f,GiftPose())
            var peak=0
            for(i in 0..100) {
                val t=i*.01f
                p.set(2f+t,.10f,.30f)
                g.press(t,false,p,0f,.533f,t)
                g.draw(t,0f)
                val b=g.batch
                assertEquals(0,b.dropped)
                assertTrue(b.used<=b.packed.size && b.used%24==0)
                peak=max(peak,b.used)
                for(k in 0 until b.used step 6) {
                    val x=Float.fromBits(b.packed[k])
                    assertTrue(x in (p.x-.16f)..(p.x+.26f) || (shot && x in -1.5f..0f))
                    for(j in 4..5)assertTrue(Float.fromBits(b.packed[k+j]) in 0f..1f)
                }
                if(i>86)assertEquals(0,b.used)
            }
            assertTrue(peak>=24*(if(shot)76 else 58))
        }
    }
    @Test fun releaseMovesTheCapAndTethersWithoutRetriggering() {
        val w=NoelWheel();val h=NoelSway()
        val dt=1f/96f
        repeat(145){ w.touch(dt,0f,0f,.581f,true);w.tick(dt);h.step(0f,0f,dt,w.winAge) }
        var lean=0f
        for(i in 1..192) {
            w.touch(dt,0f,0f,.581f,true);w.tick(dt)
            h.step(0f,0f,dt,w.winAge)
            assertEquals(1,w.issue)
            assertTrue(w.travel in 0f..1f)
            if(i==4)assertEquals(1f,w.travel,0f)
            if(i==20)assertTrue(w.travel>.08f)
            if(i>30)assertEquals(0f,w.travel,0f)
            for(swing in h.sway)lean=max(lean,abs(swing))
        }
        assertTrue(lean>.025f && lean<=.29f)
    }
    @Test fun syrupRisesFromTheSeatAndEndsFlushAtEverySamplingRate() {
        val fluid=NoelSyrup()
        for(rate in listOf(30,72,90,120)){
            var last=-1f
            for(i in 0..rate){
                val f=i.toFloat()/rate
                fluid.sample(f)
                val w=fluid.weights
                assertTrue(w.all { it in 0f..1f } && w.sum()<=1.000001f)
                val height=16f*w[0]+124f*(1f-w[0]-w[1])
                assertEquals(f*124f,height,.0001f)
                assertTrue(height>last)
                last=height
            }
            assertTrue(fluid.weights.all { it==0f })
        }
    }
    @Test fun sandIsOneShotStaysInStageSpaceAndFades() {
        val dust=GoldDust()
        val pose=GiftPose()
        dust.press(0f,true,pose,0f,.526f)
        dust.draw(.102f,0f)
        assertEquals(GoldDust.SEAM*24,dust.batch.used)
        val first=dust.batch.packed.clone()
        pose.set(20f,-5f,10f)
        dust.press(.09f,true,pose,1f,0f)
        dust.draw(.102f,0f)
        assertArrayEquals(first,dust.batch.packed)
        dust.press(.8f,true,pose,1f,0f)
        dust.draw(.9f,0f)
        assertEquals(0,dust.batch.used)
        dust.press(.91f,false,pose,1f,0f)
        dust.press(1f,true,pose,0f,.526f)
        dust.fire(1f,GiftPose())
        dust.draw(1.14f,0f)
        assertEquals(dust.batch.packed.size,dust.batch.used)
        for(i in GoldDust.SEAM*24 until dust.batch.used step 6)
            assertTrue(Float.fromBits(dust.batch.packed[i])<0f)
        dust.draw(1.61f,0f)
        assertEquals(0,dust.batch.used)
        assertEquals(0,dust.batch.dropped)
    }
}
