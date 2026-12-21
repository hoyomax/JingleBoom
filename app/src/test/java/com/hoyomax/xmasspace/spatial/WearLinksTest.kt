package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import kotlin.math.*
import org.junit.Assert.*
import org.junit.Test

class WearLinksTest {
    private val eye=Vector3(0f,1.58f,0f)
    private val view=Quat(0f,0f,0f,1f)
    private val links=WearLinks()
    private val output=FloatArray(SimFrame.OUTPUT_SIZE)
    private val raw=arrayOfNulls<TrackedHead>(5)
    private var now=10_000_000_000L
    private fun head(x:Float,id:Int=0,z:Float=-1.5f,back:Boolean=false,stamp:Int=10)=
        TrackedHead(id,true,true,Vector3(x,1.56f,z),
            if(back)Quat(0f,1f,0f,0f) else view,1f,.89f,now,stamp,outline=back)
    private fun advance(vararg samples:TrackedHead){
        raw.fill(null)
        for(t in samples)if(!t.outline)raw[t.id]=t
        links.route(now,eye,view,raw,samples.filter{it.outline},output)
        now+=11_111_111L
    }
    private fun wear(index:Int){
        val b=SimFrame.hatBase(index)
        output[b]=SimFrame.HAT_WORN.toFloat()
        output[b+2]=index.toFloat()
    }
    @Test fun directRearAcquisitionCanActuallyBeAimedAt(){
        val measured=listOf(floatArrayOf(305.67f,119.83f,41.21f,39.28f),
            floatArrayOf(393.54f,140.34f,209.15f,258.19f),floatArrayOf(333.54f,267.78f,80.95f,89.9f))
        for((x,y,w,h) in measured){
            assertTrue(CrownDetector.accept(x,y,w,h))
            assertTrue(CrownDetector.range(w,h,407f,407f) in .35f..5.5f)
        }
        advance(head(0f,back=true))
        val pose=raw[0]!!
        assertTrue(pose.outline)
        val buf=SimFrame.createInputBuffer(true)
        SimFrame.writeTarget(0,pose,buf)
        val lip=GiftPose().apply{set(0f,1.5f,-.25f,0f,-.70710678f,0f,.70710678f)}
        val aim=LaserAim()
        assertTrue(aim.solve(buf,lip,CatalogueItem.CLOCK,false))
        assertTrue(aim.active && aim.target>=0)
        assertEquals(0,aim.target)
    }
    @Test fun turnOcclusionAndDetectorRenumberingNeverChangeTheWearer(){
        advance(head(.08f,1))
        val epoch=raw[0]!!.epoch
        wear(0)
        repeat(15){advance()}
        val buffer=SimFrame.createInputBuffer(true)
        assertTrue(raw[0]!!.displayOnly)
        SimFrame.writeTarget(0,raw[0],buffer)
        assertEquals(0f,buffer[SimFrame.targetBase(0)],0f)
        repeat(360){
            advance(head(.08f+it*.001f,2,-1.53f,true))
            assertEquals(epoch,raw[0]!!.epoch)
            assertEquals(1,raw.count{it!=null})
        }
        assertEquals(.44f,raw[0]!!.position.x,.02f)
        advance(head(.44f,3,stamp=26),head(.42f,0,-1.39f,true))
        assertEquals(1,raw.count{it!=null})
        assertFalse(raw[0]!!.outline)
        repeat(2800){advance()}
        assertNull(raw[0])
        advance(head(.42f,2,stamp=53))
        assertEquals(epoch,raw[0]!!.epoch)
        assertEquals(0,raw[0]!!.id)
    }
    @Test fun noHatTransferToDistantStrangerWithRecycledSlot(){
        advance(head(-.45f))
        wear(0)
        repeat(240){advance()}
        advance(head(.76f,stamp=11))
        assertNull(raw[0])
        assertEquals(.76f,raw[1]!!.position.x,0f)
        advance(head(-.49f,4,stamp=37),head(.75f,stamp=11))
        assertEquals(-.49f,raw[0]!!.position.x,0f)
    }
    @Test fun fiveFacesAndBoxesDoNotDuplicateAtCrossing(){
        repeat(81){frame->
            val x=-.5f+frame*.0125f
            advance(head(x,0),head(-x,1,-2f),head(.8f,2),head(-.8f,3),head(.12f,4,-2.9f),
                head(-x,1,-2.02f,true))
            repeat(5){assertNotNull(raw[it]);wear(it)}
        }
        assertTrue(raw[0]!!.position.x>.44f)
        assertTrue(raw[1]!!.position.x<-.44f)
    }
    @Test fun movingJitterRejectionAndTurnInPlace(){
        var worst=0f;var blur=0f
        for(i in 0 until 360){
            val x=-.36f+.002f*i
            val noise=if((i/3)%2==0)1f else -1f
            val v=head(x+.006f*noise,z=-1.55f+.022f*noise)
            advance(v)
            if(i>80){
                val p=raw[0]!!.position
                blur=max(blur,abs(p.x-x))
                worst=max(worst,abs(p.z+1.55f))
            }
        }
        println("moving max lateral error $blur, max depth error $worst")
        assertTrue(blur<.024f && worst<.014f)
    }
}
