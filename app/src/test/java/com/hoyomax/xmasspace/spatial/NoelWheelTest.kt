package com.hoyomax.xmasspace.spatial

import kotlin.math.*
import org.junit.Assert.*
import org.junit.Test

class NoelWheelTest {
    private val dt=1f/90f
    private fun point(w:NoelWheel,n:Float,depth:Float=.011f,step:Float=dt,fingers:Int=1) {
        val a=n*NoelWheel.STEP
        val r=NoelWheel.FACE-depth
        w.touch(step,0f,-sin(a)*r,cos(a)*r,true,fingers)
    }
    private fun lift(w:NoelWheel)=w.touch(dt,.2f,0f,.7f,true)
    private fun spinning(hz:Int,sign:Float=1f)=NoelWheel().apply {
        for(i in 0..hz)wind(sign*2f*PI.toFloat()*i/hz)
        releaseCrank()
    }
    @Test fun everyStationCanStillBeSelectedAndChargedAfterRelease() {
        val catalogue=intArrayOf(1,0,2,14,6,3,4,5,7,8,9,10,11,12,13,15,16,17)
        for(hz in listOf(30,60,72,90,120))for(i in catalogue.indices) {
            val t=1f/hz
            val w=NoelWheel()
            val side=i-2f
            repeat(hz/8){point(w,side,step=t);w.tick(t)}
            assertEquals(2,w.front)
            assertEquals(i,w.selected)
            assertEquals(NoelWheel.Mode.FILL,w.mode)
            var level=w.fill
            repeat(2*hz) {
                if(w.mode==NoelWheel.Mode.FILL) {
                    w.tick(t);point(w,side,step=t)
                    assertTrue(w.fill>=level);level=w.fill
                }
                assertEquals(0f,w.phase,0f)
            }
            assertEquals(NoelWheel.Mode.OUTPUT,w.mode)
            assertFalse(w.offered)
            repeat(hz*4){w.tick(t);point(w,side,step=t)}
            assertTrue(w.offered)
            assertEquals(catalogue[i],CatalogueItem.entries[w.selected].key)
            w.consume()
            repeat(hz){w.tick(t);point(w,side,step=t)}
            assertEquals(NoelWheel.Mode.IDLE,w.mode)
        }
    }
    @Test fun dwellCrossesSeamsThenBrakesMonotonicallyAndChargesFromZero() {
        for(hz in listOf(30,48,60,72,90,96,120))for(sign in listOf(1f,-1f))for(depth in listOf(.001f,.011f)) {
            val t=1f/hz
            val w=spinning(hz,sign)
            fun touch()=point(w,0f,depth,t)
            repeat(1+hz*3/2) {
                touch();w.tick(t)
                assertEquals(NoelWheel.Mode.COAST,w.mode)
                assertEquals(0f,w.fill,0f)
            }
            val start=w.velocity
            touch()
            assertEquals(NoelWheel.Mode.BRAKE,w.mode)
            assertEquals(start,w.velocity,0f)
            var steps=0
            while(w.mode==NoelWheel.Mode.BRAKE && steps<hz) {
                val v=abs(w.velocity)
                val a=w.phase
                if(steps>0)touch()
                w.tick(t);steps++
                assertTrue(w.velocity*sign>=0f && abs(w.velocity)<=v+.0001f)
                assertTrue(sign*NoelWheel.wrap(w.phase-a)>=-.0001f)
                assertEquals(0f,w.fill,0f);assertEquals(0f,w.travel,0f)
            }
            assertTrue(steps*t in .42f.. .72f)
            assertEquals(NoelWheel.Mode.CONFIRM,w.mode)
            assertEquals(0f,w.velocity,0f)
            assertEquals(round(w.phase),w.phase,0f)
            assertEquals(w.front,w.selected)
            touch();w.tick(t)
            assertEquals(NoelWheel.Mode.FILL,w.mode)
            assertEquals(0f,w.fill,0f)
            repeat(3*hz/2){touch();w.tick(t)}
            assertEquals(0,w.issue)
            touch();w.tick(t)
            assertEquals(1,w.issue)
            repeat(4*hz){touch();w.tick(t)}
            assertEquals(1,w.issue)
        }
    }
    @Test fun brokenDwellNeverBorrowsTimeOrDisturbsFreeSpin() {
        for(cancel in 0..5) {
            val w=spinning(90)
            val free=spinning(90)
            fun advance(){w.tick(dt);free.tick(dt)}
            repeat(126){point(w,0f);advance()}
            when(cancel) {
                0->lift(w)
                1->point(w,.36f)
                2->w.touch(dt,0f,0f,.59f,false)
                3->w.touch(.15f,0f,0f,.59f,true)
                4->w.touch(dt,Float.NaN,0f,.59f,true)
                else->w.touch(dt,.12f,0f,.59f,true)
            }
            advance()
            repeat(129){point(w,0f);advance()}
            assertEquals(NoelWheel.Mode.COAST,w.mode)
            assertEquals(free.phase,w.phase,0f)
            repeat(8){point(w,0f);advance()}
            assertEquals(NoelWheel.Mode.BRAKE,w.mode)
        }
    }
    @Test fun releaseDuringOrAfterBrakeAllowsANewPressWithoutCarryOver() {
        for(cancel in 0..2) {
            val w=spinning(90)
            repeat(141){point(w,0f);w.tick(dt)}
            assertEquals(NoelWheel.Mode.BRAKE,w.mode)
            if(cancel==2) {
                repeat(91){point(w,0f);w.tick(dt)}
                assertTrue(w.fill>0f)
            }
            repeat(105){
                if(cancel==1)w.touch(dt,0f,0f,.58f,false) else lift(w)
                w.tick(dt)
            }
            assertEquals(NoelWheel.Mode.CONFIRM,w.mode)
            assertEquals(0f,w.fill,0f);assertEquals(0,w.issue)
            repeat(136){point(w,0f);w.tick(dt)}
            assertEquals(0,w.issue)
            point(w,0f)
            assertEquals(1,w.issue)
        }
    }
    @Test fun sidePressKeepsDrumStillAndLiftRearmsAtRest() {
        val w=NoelWheel()
        repeat(4){point(w,1f);w.tick(dt)}
        assertEquals(NoelWheel.Mode.FILL,w.mode)
        assertEquals(3,w.selected)
        lift(w)
        repeat(30){w.tick(dt)}
        assertEquals(2,w.front)
        assertEquals(0f,w.phase,0f)
        point(w,0f)
        assertEquals(NoelWheel.Mode.FILL,w.mode)
        assertEquals(0f,w.fill,0f)
    }
    @Test fun crankReversesAndAutomaticSelectionOnlyAligns() {
        for(direction in listOf(1f,-1f)){
            val w=NoelWheel()
            repeat(50){w.wind(direction*it*.13f)}
            val before=w.phase
            w.releaseCrank()
            assertTrue(before*w.velocity<0)
            repeat(750){w.tick(dt)}
            assertFalse(w.offered);assertEquals(w.selected,w.front)
        }
    }
    @Test fun fullCrankUnwindsSevenRevolutionsBeforeFinalDetent() {
        for(hz in listOf(30,60,72,90,120))for(direction in listOf(-1f,1f)){
            val w=NoelWheel()
            repeat(hz+1){i->
                val a=direction*2f*PI.toFloat()*i/hz
                w.wind(atan2(sin(a),cos(a)))
            }
            val origin=w.phase
            w.releaseCrank()
            var previous=abs(w.velocity)
            var elapsed=0f
            while(w.mode==NoelWheel.Mode.COAST && elapsed<9f) {
                w.tick(1f/hz);elapsed+=1f/hz
                assertTrue(abs(w.velocity)<=previous+.0001f)
                previous=abs(w.velocity)
            }
            assertEquals(NoelWheel.Mode.ALIGN,w.mode)
            assertEquals(direction*7f,(w.phase-origin)/18f,.0001f)
            assertTrue(elapsed in 5.8f..6f)
            repeat(hz){w.tick(1f/hz)}
            assertEquals(NoelWheel.Mode.CONFIRM,w.mode)
            assertFalse(w.offered)
        }
    }
    @Test fun swipeMomentumTracksSpeedAndDirectionEvenOnDeepFirstContact() {
        fun swipe(d:Float):Float {
            val w=NoelWheel()
            repeat(12){point(w,d*it,.012f,fingers=2);w.tick(dt)}
            assertEquals(NoelWheel.Mode.DRAG,w.mode)
            lift(w)
            val v=w.velocity
            repeat(750){w.tick(dt)}
            assertFalse(w.offered);return v
        }
        assertTrue(swipe(.16f)>swipe(.052f));assertTrue(swipe(-.15f)<0)
    }
    @Test fun strictThresholdAndAnyBreakRestartsTheHold() {
        for(hz in listOf(30,60,72,90,120))for(cancel in 0..3) {
            val t=1f/hz
            val w=NoelWheel()
            fun press() {point(w,0f,step=t);w.tick(t)}
            repeat(1+hz*3/2){press()}
            assertEquals(NoelWheel.Mode.FILL,w.mode)
            when(cancel) {
                0->lift(w)
                1->point(w,0f,.003f,t)
                2->w.touch(t,0f,0f,.58f,false)
                else->w.touch(.25f,0f,0f,.58f,true)
            }
            repeat(hz*2){w.tick(t)}
            assertEquals(0f,w.fill,0f)
            repeat(1+hz*3/2){press()}
            assertEquals(NoelWheel.Mode.FILL,w.mode)
            press()
            assertEquals(NoelWheel.Mode.OUTPUT,w.mode)
        }
    }
    @Test fun steadySpinCarriesEveryHangerAlongTheOutwardNormal(){
        for(hz in listOf(30,60,72,90,120)){
            val motion=NoelSway()
            val dt=1f/hz
            var angle=0f
            motion.step(angle,0f,dt)
            for(speed in listOf(18f,-18f,12f,-12f)){
                repeat(hz*2){n->
                    // Include the 18-detent wrap and both directions.
                    angle=(angle+speed*dt).mod(2f*PI.toFloat())
                    motion.step(angle,speed,dt)
                    if(n>=hz/2){
                        for(i in 0..35){
                            val outward=angle+(if(i%18<9)1 else -1)*((i%9)+.5f)*NoelWheel.STEP+.033128f+PI.toFloat()
                            for(chain in arrayOf(motion.ties,motion.cords,motion.bows,motion.bells)){
                                // r*w^2 is at least 86 m/s^2. Permit 10 degrees
                                // of deflection for gravity and the spring lag.
                                assertTrue(cos(chain[i]-outward)>.9848077f)
                            }
                        }
                    }
                }
            }
        }
    }

    @Test fun pendulumsStayOutsideSolidDrumDuringReversalAndBraking() {
        for(hz in listOf(30,60,72,90,120)){
            val hang=NoelSway()
            val dt=1f/hz
            var angle=0f
            var lag=0f
            repeat(hz*9) { n ->
                val rate=when(n/hz){0,1->18f;2,3->-18f;else->0f}
                angle+=dt*rate
                hang.step(angle,rate,dt)
                for(i in 0..35){
                    val phi=angle+(if(i%18<9)1 else -1)*((i%9)+.5f)*NoelWheel.STEP+.033128f
                    fun diff(a:Float,b:Float)=abs(atan2(sin(a-b),cos(a-b)))
                    assertTrue(diff(hang.ties[i],hang.cords[i])<=.4601f)
                    assertTrue(diff(hang.cords[i],hang.bows[i])<=.3201f)
                    val relative=diff(hang.bells[i],hang.bows[i])
                    assertTrue(relative<=.1351f)
                    lag=max(lag,relative)
                    // Minimum signed distance along the anchor's radial normal.
                    val elbow=.60383f-.030f*cos(hang.ties[i]-phi)
                    val knot=elbow-.032f*cos(hang.cords[i]-phi)
                    val bell=knot-.006f*cos(hang.bows[i]-phi)-.053f*cos(hang.bells[i]-phi)
                    assertTrue(elbow>.610f && knot-.044f>.5674f && bell-.027f>.5674f)
                }
            }
            assertTrue(lag>.06f)
            assertEquals(0f,hang.bells[4],.01f)
            assertFalse(hang.step(angle,0f,dt))
        }
    }
    @Test fun independentBellsAndRibbonsSwingThroughRestThenSettle() {
        fun wrap(x:Float)=atan2(sin(x),cos(x))
        for(hz in intArrayOf(30,60,72,90,120))for(sign in listOf(-1f,1f)) {
            val h=1f/hz
            val motion=NoelSway()
            var angle=0f
            repeat(2*hz){ i ->
                val rate=sign*min(18f,18f*(2*hz-i)/hz)
                angle+=h*rate
                motion.step(angle,rate,h)
            }
            val rest=NoelSway().also { it.step(angle,0f,h) }
            val high=FloatArray(36)
            val low=FloatArray(36)
            var split=0f
            repeat(6*hz){ j ->
                motion.step(angle,0f,h)
                for(i in 0..35) {
                    val d=if(i%2==0)wrap(motion.bells[i]-rest.bells[i])
                          else wrap(motion.bows[i]-rest.bows[i])
                    if(j<hz*2) {
                        high[i]=max(high[i],d);low[i]=min(low[i],d)
                        if(i<18)split=max(split,abs(wrap(motion.bows[i]-motion.bows[i+18])))
                    }
                }
            }
            assertTrue(split>.02f)
            for(parity in 0..1) {
                assertTrue("No inertia at $hz Hz on type $parity",
                    (parity..35 step 2).any { high[it]>.06f && low[it]<-.06f })
            }
            assertFalse(motion.step(angle,0f,h))
            for(i in 0..35)assertEquals(0f,wrap(motion.bows[i]-rest.bows[i]),.002f)
        }
    }

    @Test fun sidewaysSwingAndSilkTwistSurviveTheLastDetent() {
        for(hz in intArrayOf(30,60,72,90,120)) for(sign in listOf(-1f,1f)) {
            val w=NoelWheel()
            val sim=NoelSway()
            val h=1f/hz
            var prior=0f
            fun step() {
                val a=w.phase
                sim.step(a*NoelWheel.STEP,NoelWheel.wrap(a-prior)*NoelWheel.STEP/h,h)
                prior=a
            }
            for(k in 0..hz) { w.wind(sign*2f*PI.toFloat()*k/hz);step() }
            w.releaseCrank()
            repeat(7*hz) {
                if(w.mode==NoelWheel.Mode.COAST || w.mode==NoelWheel.Mode.ALIGN){w.tick(h);step()}
            }
            assertEquals(NoelWheel.Mode.CONFIRM,w.mode)
            val changes=IntArray(36)
            val previous=FloatArray(36)
            var lateLean=0f;var lateTwist=0f
            for(k in 0 until 6*hz) {
                step()
                for(i in 0..35) {
                    val v=sim.sway[i]
                    if(abs(v)>.012f) {
                        if(previous[i]*v<0f)changes[i]++
                        previous[i]=v
                    }
                    if(k in hz..2*hz) {
                        lateLean=max(lateLean,abs(v))
                        lateTwist=max(lateTwist,abs(sim.twist[i]))
                    }
                }
            }
            assertTrue(changes.count { it>=2 }>=24)
            assertTrue(lateLean>.022f && lateTwist>.035f)
            assertFalse(sim.step(w.phase*NoelWheel.STEP,0f,h))
        }
    }

    @Test fun exactAuthoredLaunchBeforeApproach() {
        val m=NoelMotion()
        val eye=GiftPose()
        m.skip();m.begin(SimFrame.createInputBuffer(true),dt,eye,false)
        repeat(137){point(m.wheel,0f);if(m.wheel.mode!=NoelWheel.Mode.OUTPUT)m.wheel.tick(dt)}
        val out=GiftPose()
        fun checkAt(x:Float,y:Float,z:Float,size:Float){
            val sample=GiftPose().apply{set(x,y,z);parent(m.pose)}
            m.delivery(out,eye,.23f)
            assertEquals(sample.x,out.x,.0002f);assertEquals(sample.y,out.y,.0002f)
            assertEquals(sample.z,out.z,.0002f);assertEquals(size*.23f,out.scale,.0002f)
            assertFalse(m.wheel.offered)
        }
        m.wheel.tick(.1f);checkAt(.2262f,.0197f,.0290f,.0554f)
        m.wheel.tick(.4f);checkAt(.5886f,.0018f,.0515f,1.28f)
        m.wheel.tick(50f/30f-.5f);checkAt(.7766f,.0112f,.0894f,1.28f)
        m.wheel.tick(NoelWheel.APPROACH*.5f)
        m.delivery(out,eye,.23f)
        assertEquals(.23f*1.14f,out.scale,.0002f)
        m.wheel.tick(NoelWheel.APPROACH*.5f+.001f)
        m.delivery(out,eye,.23f)
        assertEquals(.23f,out.scale,.0002f)
        m.delivery(out,eye,.23f)
        assertTrue(m.wheel.offered)
        assertEquals(-.45f,out.z,.001f)
        eye.set(.10f,0f,-.14f)
        m.delivery(out,eye,.23f)
        assertEquals(-.45f,out.z,.001f)
        assertEquals(-.19f,out.x,.001f)
    }
    @Test fun badTrackingDoesNotFire() {
        val w=NoelWheel()
        repeat(3){point(w,it*.1f);w.tick(dt)}
        w.touch(dt,Float.NaN,Float.NaN,Float.NaN,false)
        repeat(300){w.tick(dt)}
        assertFalse(w.offered)
        val crank=NoelWheel()
        crank.wind(0f);crank.wind(1f);crank.cancelCrank()
        repeat(300){crank.tick(dt)}
        assertFalse(crank.offered)
    }
    @Test fun snapStartsBothHandsButRegularPinchAndInterruptedSamplesDoNot() {
        for(h in listOf(0,SimFrame.IN_RIGHT_HAND)){
            val m=NoelMotion();val eye=GiftPose()
            val input=SimFrame.createInputBuffer(true)
            input[h]=1f;input[h+1]=.08f;input[h+4]=.08f;input[h+7]=.081f
            fun next(){m.begin(input,dt,eye,false)}
            next();input[h+7]=.01f;next();assertFalse(m.started)
            input[h+4]=.14f;input[h+7]=.082f;next()
            input[h]=0f;next();input[h]=1f;input[h+7]=.02f;next()
            assertFalse(m.started)
            input[h+7]=.082f;next();input[h+7]=.02f;next()
            assertTrue(m.started);assertFalse(m.ready)
            val y=m.pose.y
            repeat(230){next()}
            assertTrue(m.ready);assertTrue(y-m.pose.y>2.6f)
        }
    }
    @Test fun fourGripsMoveWithoutSnappingOrDriftingAndFlamesRecover() {
        for(x in listOf(-1,1))for(z in listOf(-1,1)) {
            val input=SimFrame.createInputBuffer(true)
            val m=NoelMotion();val eye=GiftPose()
            m.skip();m.begin(input,dt,eye,false)
            val p=GiftPose()
            p.set(x*NoelMotion.PIN_X,NoelMotion.PIN_Y,z*NoelMotion.PIN_Z);p.parent(m.pose)
            val home=m.pose.x
            input[0]=1f
            fun move(d:Float,gap:Float) {
                input[1]=p.x+d-gap;input[4]=p.x+d+gap
                input[2]=p.y;input[5]=p.y;input[3]=p.z;input[6]=p.z
                m.begin(input,dt,eye,false);m.drive(input,dt,true)
            }
            move(0f,.03f);move(0f,.004f)
            assertTrue(m.moving);assertEquals(home,m.pose.x,.0001f)
            repeat(25){move(.01f*(it+1),.004f)}
            assertTrue(abs(m.tiltZ)>.1f)
            input[0]=0f;repeat(130){move(.65f,.004f)}
            assertFalse(m.moving);assertEquals(home+.25f,m.pose.x,.0001f)
            assertEquals(0f,m.tiltZ,.001f)
        }
    }
}
