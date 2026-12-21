package com.hoyomax.xmasspace.spatial

import kotlin.math.*
import org.junit.Assert.*
import org.junit.Test

class LaserAimTest {
    @Test fun recoverFromTriggerDipBeforeReleaseForAllWearables() {
        for(item in CatalogueItem.entries.filter { it != CatalogueItem.SNOWBALL }) {
            aim.clear()
            person(0,.06f,1.25f,33)
            assertTrue(aim.solve(input,lip,item,false))
            assertEquals(0,aim.target)
            // Short excursion while touching red. Never transfer to the other head.
            person(0,.81f,1.25f,33)
            person(1,.01f,1.25f,99)
            assertTrue(aim.solve(input,lip,item,true))
            assertEquals(-1,aim.target)
            person(0,.11f,1.25f,33)
            assertTrue(aim.solve(input,lip,item,true))
            assertEquals(0,aim.target)
            s.clearTargets(input)
        }
    }
    @Test fun closeWristOffsetAndLowFaceAimAreNotMisses(){
        for(item in CatalogueItem.entries.filter { it != CatalogueItem.SNOWBALL }) {
            for((x,y,z) in listOf(Triple(.223f,.075f,.42f),Triple(.035f,.30f,.64f),
                Triple(.12f,.43f,1.72f),Triple(.18f,.20f,2.1f))){
                aim.clear()
                person(0,x,z,83)
                input[s.targetBase(0)+3]=lip.y+y
                assertTrue(aim.solve(input,lip,item,false))
                assertEquals("item=$item x=$x y=$y z=$z",0,aim.target)
                aim.write(input)
                assertEquals(83f,input[s.IN_LAUNCH_EPOCH],0f)
                assertEquals(lip.y+y,aim.y+aim.dy*aim.range,.00001f)
            }
        }
    }

    @Test fun coalLocksAtShortRangeAndFollowsTheSamePersonThroughAFrameGap(){
        val coal=CatalogueItem.COAL
        person(0,.223f,.55f,83)
        assertTrue(aim.solve(input,lip,coal,false))
        assertEquals(0,aim.target)
        val b=s.targetBase(0)
        input[b]=0f
        person(1,0f,.55f,54)
        repeat(6){
            assertTrue(aim.solve(input,lip,coal,true))
            assertTrue(aim.recovering)
            assertEquals(-1,aim.target)
        }
        person(0,.205f,.55f,83)
        assertTrue(aim.solve(input,lip,coal,true))
        assertFalse(aim.recovering)
        LauncherAim.fireLoad(input,aim,coal,1)
        assertEquals(151f,input[s.IN_COMMAND_ARG],0f)
        assertEquals(1f,input[s.IN_LAUNCH_TARGET],0f)
        assertEquals(83f,input[s.IN_LAUNCH_EPOCH],0f)
        val fit=HeadCover.forProp(coal.key-12)!!
        assertEquals(15,fit.key)
        val fx=VolumeWorld()
        fx.begin(0f,0f,0f,0f,0f)
        fx.advance(0,fit.effect,true,false,false,true,0f,1f,-1f,1f,false)
        assertFalse(fx.lanes[0].openWish(fit.key))
        fx.begin(.5f,0f,0f,0f,0f)
        fx.advance(0,fit.effect,false,true,false,true,0f,1f,-1f,1f,false)
        assertTrue(fx.lanes[0].fresh)
        assertTrue(fx.lanes[0].openWish(fit.key))
        assertFalse(fx.lanes[0].openWish(fit.key))
    }
    @Test fun gapNeverGrantsACoalHitToARecycledSlotOrAnAbsentPerson(){
        val coal=CatalogueItem.COAL
        person(0,.15f,.69f,83)
        assertTrue(aim.solve(input,lip,coal,false))
        assertEquals(0,aim.target)
        s.clearTargets(input)
        assertTrue(aim.solve(input,lip,coal,true))
        assertEquals(-1,aim.target)
        person(0,.10f,.69f,84)
        assertTrue(aim.solve(input,lip,coal,true))
        assertEquals(-1,aim.target)
        aim.write(input)
        assertEquals(-1f,input[s.IN_LAUNCH_TARGET],0f)
        assertTrue(aim.solve(input,lip,coal,false))
        assertEquals(0,aim.target)
        assertTrue(aim.solve(input,lip,CatalogueItem.SNOWBALL,false))
        person(0,.223f,.55f,84)
        assertTrue(aim.solve(input,lip,CatalogueItem.SNOWBALL,false))
        assertEquals(-1,aim.target)
    }
    @Test fun silhouettesNeedIndependentEvidenceForFastConfirmation(){
        assertEquals(1,CrownDetector.support(1,.94f,false,300000000L))
        assertEquals(1,CrownDetector.support(1,.80f,true,300000000L))
        assertEquals(1,CrownDetector.support(1,.94f,true,590000000L))
        assertEquals(1,CrownDetector.support(1,.97f,true,0))
        assertEquals(2,CrownDetector.support(1,.94f,true,304000000L))
        assertEquals(2,CrownDetector.support(2,.74f,false,310000000L))
    }

    @Test fun distinctionBetweenPendingCameraAndAnExplicitMiss(){
        for(item in CatalogueItem.entries){
            s.clearTargets(input)
            aim.clear()
            assertTrue(aim.solve(input,lip,item,false))
            assertTrue(aim.solve(input,lip,item,true))
            LauncherAim.fireLoad(input,aim,item,0)
            val expected=if(item==CatalogueItem.SNOWBALL)-1f else s.AWAIT_HEAD
            assertEquals(expected,input[s.IN_LAUNCH_TARGET],0f)
            person(0,.82f,1.25f,17)
            assertTrue(aim.solve(input,lip,item,true))
            aim.write(input)
            assertEquals(-1f,input[s.IN_LAUNCH_TARGET],0f)
            s.clearTargets(input)
            assertTrue(aim.solve(input,lip,item,true))
            aim.write(input)
            assertEquals(-1f,input[s.IN_LAUNCH_TARGET],0f)
        }
    }
    @Test fun firstExposureDuringNearShotGraceResolvesWithoutWaitingForTimeout(){
        for(item in CatalogueItem.entries){
            aim.clear()
            s.clearTargets(input)
            assertTrue(aim.solve(input,lip,item,false))
            repeat(9){assertTrue(aim.solve(input,lip,item,true))}
            assertEquals(if(item==CatalogueItem.SNOWBALL)0f else .14f,aim.recoveryDelay,.0001f)
            person(1,.21f,.51f,99)
            assertTrue(aim.solve(input,lip,item,true))
            assertEquals(0f,aim.recoveryDelay,0f)
            if(item!=CatalogueItem.SNOWBALL)assertEquals(1,aim.target)
        }
    }

    private val s = SimFrame
    private val input = s.createInputBuffer(crowd=true)
    private val lip = GiftPose().apply { set(.12f,1.45f,-.32f,0f,-.70710678f,0f,.70710678f) }
    private val aim = LaserAim()
    private fun person(slot:Int, x:Float, distance:Float, stamp:Int=1) {
        val b=s.targetBase(slot)
        input[b]=1f; input[b+1]=1f
        input[b+2]=lip.x+x; input[b+3]=lip.y+.075f; input[b+4]=lip.z-distance
        input[b+9]=1f; input[s.IN_EPOCHS+slot]=stamp.toFloat()
    }
    private fun update(pin:Boolean=false,item:CatalogueItem=CatalogueItem.TREE) =
        aim.update(input,lip,item,pin)

    @Test fun softBeamEndsHalfwayAlongTheFullShotForEveryTarget() {
        for (item in CatalogueItem.entries) for (slot in 0..4) {
            s.clearTargets(input)
            val range=.75f+slot*1.55f
            person(slot,.042f,range,13)
            assertTrue(update(false,item))
            assertEquals(slot,aim.target)
            LauncherAim.fireLoad(input,aim,item,0)
            val b=s.targetBase(slot)
            val i=s.IN_LAUNCH_RAY
            assertEquals(slot+1,input[s.IN_LAUNCH_TARGET].toInt())
            assertEquals(13,input[s.IN_LAUNCH_EPOCH].toInt())
            val expected=floatArrayOf(input[b+2], input[b+3] -
                (if(item==CatalogueItem.SNOWBALL).11f else 0f),input[b+4])
            val q=LaserSight.beamRotation(aim.dx,aim.dy,aim.dz)
            val base=GiftPose().apply { set(aim.x,aim.y,aim.z,q.x,q.y,q.z,q.w) }
            val tip=GiftPose().apply { set(0f,LaserSight.visibleLength(aim.range),0f);parent(base) }
            assertTrue(LaserSight.taper(1f)<.2f*LaserSight.taper(0f))
            for (k in 0..2) {
                val end=input[i+k]+input[i+3+k]*input[s.IN_LAUNCH_RANGE]
                assertEquals(expected[k],end,.00001f)
                assertEquals((input[i+k]+expected[k])*.5f,floatArrayOf(tip.x,tip.y,tip.z)[k],.00001f)
            }
        }
    }

    @Test fun telescopeMovesOnlyAlongTheRenderedBoreAtAnyRollOrScale() {
        for (j in -8..8) {
            val yaw=.19f*j; val roll=.26f*j
            val barrel=GiftPose().apply {
                set(.4f,1.22f,-.38f,cos(yaw)*sin(roll),sin(yaw)*cos(roll),
                    -sin(yaw)*sin(roll),cos(yaw)*cos(roll),1.18f)
            }
            for (travel in listOf(.068503f,.07766f,.036f,0f)) {
                val mouth=GiftPose()
                LauncherAim.bore(mouth,barrel,travel)
                assertTrue(aim.update(input,mouth,CatalogueItem.CLOCK,false))
                val span=(.4015593f-travel)*barrel.scale
                assertEquals(barrel.x+aim.dx*span,aim.x,.00001f)
                assertEquals(barrel.y+aim.dy*span,aim.y,.00001f)
                assertEquals(barrel.z+aim.dz*span,aim.z,.00001f)
            }
        }
    }

    @Test fun lockFollowsMovingWearerThroughTriggerDelayEvenWhenAnotherCrosses() {
        for(hz in listOf(60,72,90,120)) {
            aim.clear()
            person(0,.32f,2f);person(4,0f,2f,37)
            assertTrue(update());assertEquals(4,aim.target)
            for(f in 1..ceil(BreechClock.PRESS*hz).toInt()) {
                val u=f/(BreechClock.PRESS*hz)
                lip.x=.12f+.02f*sin(4f*u)
                lip.z=-.32f-.0685f*u
                person(4,.29f*u,2f+.12f*u,37)
                person(0,.32f*(1f-u),2f)
                assertTrue(update(true))
                assertEquals(4,aim.target)
                assertEquals(input[s.targetBase(4)+2],aim.x+aim.dx*aim.range,1e-5f)
            }
            aim.write(input)
            assertEquals(5,input[s.IN_LAUNCH_TARGET].toInt())
            assertEquals(37,input[s.IN_LAUNCH_EPOCH].toInt())
        }
    }

    @Test fun lostOrRecycledHeadAndLargeSwingCancelInsteadOfSwitchingPeople() {
        person(1,.02f,1.9f);person(2,.045f,2f)
        assertTrue(update());assertEquals(1,aim.target)
        person(1,.01f,1.9f,2)
        assertFalse(update(true));assertFalse(aim.active)
        assertTrue(update())
        input[s.targetBase(1)+1]=0f
        assertFalse(update(true));assertTrue(update());assertEquals(2,aim.target)
        lip.set(lip.x,lip.y,lip.z)
        assertFalse(update(true))
    }

    @Test fun freeShotStaysFreeAndNearerPersonOccludesBackground() {
        input[s.IN_GAZE_DX]=1f
        assertTrue(update());assertEquals(-1,aim.target)
        person(0,0f,3f);person(2,.025f,1.8f)
        assertTrue(update(true));aim.write(input)
        assertEquals(-1f,input[s.IN_LAUNCH_TARGET],0f)
        assertEquals(-1f,aim.dz,1e-6f)
        assertTrue(update());assertEquals(2,aim.target)
        repeat(20) {
            person(1,0f,1.82f)
            person(2,.025f+.003f*sin(it.toFloat()),1.8f)
            assertTrue(update());assertEquals(2,aim.target)
        }
    }

    @Test fun noReticleForInvalidPoseOrPersonOutsideBarrelCone() {
        person(0,.48f,2f)
        assertTrue(update());assertEquals(-1,aim.target)
        lip.x=Float.NaN
        assertFalse(update());assertFalse(aim.active)
    }
    @Test fun mechanicalDelayCanAcquireAFirstPersonForAllSeventeenWearables(){
        for(item in CatalogueItem.entries){
            aim.clear()
            s.clearTargets(input)
            assertTrue(aim.solve(input,lip,item,false))
            assertTrue(aim.active);assertEquals(-1,aim.target)
            person(3,.18f,1.3f,44)
            assertTrue(aim.solve(input,lip,item,true))
            if(item==CatalogueItem.SNOWBALL) {
                assertEquals(-1,aim.target)
                continue
            }
            assertTrue(aim.active)
            assertEquals(3,aim.target)
            person(0,0f,1.2f)
            assertTrue(aim.solve(input,lip,item,true))
            assertEquals(3,aim.target)
            person(3,.18f,1.3f,45)
            assertTrue(aim.solve(input,lip,item,true))
            assertEquals(-1,aim.target)
            // Another head directly on the axis must not steal a lost lock.
            assertTrue(aim.solve(input,lip,item,true))
            assertEquals(-1,aim.target)
            aim.write(input)
            assertEquals(-1f,input[s.IN_LAUNCH_TARGET],0f)
            assertTrue(aim.solve(input,lip,item,false))
            assertEquals(0,aim.target)
        }
    }
    @Test fun foreheadIsNotAWallAndAnActualObstructionStillBlocks(){
        assertFalse(aim.obstructed(1.87f,2f,1f,false))
        assertTrue(aim.obstructed(1.6f,2f,1f,false))
        assertTrue(aim.obstructed(1.87f,2f,1f,true))
    }
}
