package com.hoyomax.xmasspace.spatial

import org.junit.Test
import org.junit.Assert.*

class RackPlacementTest {
    @Test fun handleDragReleaseAndReset(){
        val r=RackPlacement();val base=GiftPose();val p=GiftPose()
        base.set(2f,1.6f,-3f,0f,.5f,0f,.8660254f)
        r.refresh(base)
        val old=r.knob[1].x
        val a=r.knob[0]
        p.set(a.x,a.y+.02f,a.z)
        assertEquals(0,r.begin(p))
        p.x+=.29f;p.y+=.09f;p.z-=.26f
        r.step(p,true);r.refresh(base)
        assertEquals(p.x,a.x,.0001f)
        assertEquals(p.z,a.z,.0001f)
        assertEquals(old,r.knob[1].x,.00001f)
        r.step(p,false);r.refresh(base)
        assertEquals(-1,r.moving)
        assertEquals(2.29f,r.rows[0].x,.00001f)
        r.refresh(base,true)
        assertEquals(2f,r.rows[0].x,.00001f)
    }
    @Test fun remotePinchSelectsOnlyAlignedReachableItems(){
        val eye=GiftPose();val hand=GiftPose();val item=GiftPose()
        hand.set(0f,0f,-.3f)
        item.set(0f,0f,-.8f)
        assertTrue(AirPick.score(eye,hand,item,.06f)<1f)
        item.set(.28f,0f,-.8f)
        assertEquals(Float.MAX_VALUE,AirPick.score(eye,hand,item,.06f),0f)
        item.set(0f,0f,-.1f)
        assertEquals(Float.MAX_VALUE,AirPick.score(eye,hand,item,.08f),0f)
        assertEquals(0f,AirPick.travel(.10f),0f)
        for(i in 1..45)assertTrue(AirPick.travel(i*.01f)>=AirPick.travel((i-1)*.01f))
        assertEquals(1f,AirPick.travel(.275f),0f)
    }
    @Test fun swipesAcrossAnAirGap(){
        val r=RackPlacement();val eye=GiftPose();val p=GiftPose();r.refresh(eye)
        p.set(-.142f,.018f,-.19f)
        assertEquals(0,AirPick.swipeRow(r.rows,p,eye))
        p.set(-.142f,-.106f,-.2f)
        assertEquals(1,AirPick.swipeRow(r.rows,p,eye))
        p.set(.22f,0f,-.19f)
        assertEquals(-1,AirPick.swipeRow(r.rows,p,eye))
    }
}
