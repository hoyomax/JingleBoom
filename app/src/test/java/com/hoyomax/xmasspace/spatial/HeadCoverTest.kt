package com.hoyomax.xmasspace.spatial

import org.junit.Test
import org.junit.Assert.*

class HeadCoverTest {
    @Test fun selectionIsIndependentOfBothNativePools() {
        val out=SimFrame.createDisplayBuffer()
        for(slot in 0 until SimFrame.HAT_COUNT) {
            out[SimFrame.OUT_HAT_STYLE_BASE+slot]=0f
            for(id in 1..12) {
                out[SimFrame.OUT_WINTER_IDS]=(id shl (4*slot)).toFloat()
                val fit=HeadCover.read(out,slot)
                assertEquals(id in listOf(3,4,9,10),fit!=null)
                if(fit!=null)assertEquals(id-1,fit.key)
            }
            out[SimFrame.OUT_WINTER_IDS]=0f
            assertNull(HeadCover.forProp(0))
            for(id in 1..5) {
                out[SimFrame.OUT_HAT_STYLE_BASE+slot]=((id shl 4) or 3).toFloat()
                assertEquals(id,SimFrame.hoodProp(out,slot))
                assertEquals(3,SimFrame.hatStyle(out,slot))
                val fit=HeadCover.read(out,slot)!!
                assertEquals(id+12,fit.key)
                assertTrue(SimFrame.wearableName(out,slot).endsWith("头套"))
            }
        }
    }

    @Test fun allNineShellsAndTheirCrestsGrowAboutTheSameSkullCentre() {
        val covers=(1..12).mapNotNull(HeadCover::forWinter)+(0..5).mapNotNull(HeadCover::forProp)
        assertEquals(9,covers.size)
        val widths=listOf(1.33f,1.47f,1.36f,1.38f,3.05f,4f,2.83f,2.54f,3.15f)
        val heights=listOf(1.72f,1.70f,1.53f,1.49f,3.33f,4.38f,3.30f,2.80f,3.57f)
        val depths=listOf(1.55f,1.55f,1.58f,1.37f,3.35f,3.77f,3.08f,3.83f,3.85f)
        val crests=listOf(.298f,.185f,.200f,.165f,.150f,.200f,.148f,.092f,.173f)
        val center=-.0735f
        assertEquals(center,HeadCover.wearY(center),.000001f)
        assertEquals(.024f,HeadCover.wearZ(.024f),.000001f)
        for((i,cover) in covers.withIndex()) {
            assertEquals(widths[i]*1.30f,cover.sx,.000001f)
            assertEquals(heights[i]*1.30f,cover.sy,.000001f)
            assertEquals(depths[i]*1.30f,cover.sz,.000001f)
            assertEquals((crests[i]-center)*1.30f,cover.crest-center,.000001f)
        }
    }

    @Test fun deckTransmitsTrueCatalogueKeyEvenAfterRackRotation() {
        val input=FloatArray(SimFrame.CROWD_INPUT_SIZE)
        for(key in 0..17) for(slot in 0..2) {
            val item=CatalogueItem.forKey(key)
            val aim=LaserAim()
            assertTrue(aim.update(input,GiftPose(),item,false))
            LauncherAim.fireLoad(input,aim,item,slot)
            assertEquals(SimFrame.CMD_FIRE_LOAD,input[SimFrame.IN_COMMAND].toInt())
            assertEquals(10*key+slot,input[SimFrame.IN_COMMAND_ARG].toInt())
        }
        assertEquals(0f, HeadCover.blend(0f),0f)
        assertEquals(1f, HeadCover.blend(.38f),0f)
    }

    @Test fun fiveSharedTrailsLandOnceWithNoShatterAndIndependentTitleClearance() {
        val world=VolumeWorld()
        val launches=IntArray(5)
        for(f in 0..180) {
            val t=f/90f
            world.begin(t,0f,1.6f,0f,0f)
            for(i in 0..4) {
                val fit=HeadCover.forProp(i+1)!!
                val flight=f<62
                world.advance(i,fit.effect,flight,!flight,false,true,(i-2)*.39f,1.6f,-1f-t,1f,false)
                val lane=world.lanes[i]
                lane.crest=fit.crest
                if(lane.fresh)launches[i]++
                assertTrue(lane.hat)
                if(f>62) {
                    assertTrue(lane.active)
                    assertTrue(world.titleLift(lane) in fit.crest..fit.crest+.03f)
                }
            }
            world.finish()
            for(i in 10..13)assertFalse(world.lanes[i].active)
            if(f in 20..50)assertTrue(world.flight.used>0)
            assertEquals(0,world.solid.dropped+world.light.dropped+world.flight.dropped)
        }
        assertArrayEquals(intArrayOf(1,1,1,1,1),launches)
    }
}
