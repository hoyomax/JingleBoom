package com.hoyomax.xmasspace.spatial

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DoubaoCommandRouterTest {
    @Test
    fun parsesDoubaoRecolorAndRecallUtterances() {
        val recolor = DoubaoCommandRouter.parse("帮我改个颜色")
        assertNotNull(recolor)
        assertEquals(DoubaoAction.RecolorGazedHat(-1), recolor!!.action)

        val recolorExplicit = DoubaoCommandRouter.parse("换个颜色", explicitHatIndex = 2)
        assertEquals(DoubaoAction.RecolorGazedHat(2), recolorExplicit!!.action)

        for (phrase in listOf("帽子收回", "收回帽子", "全部收回", "收", "收!", "收！")) {
            val d = DoubaoCommandRouter.parse(phrase)
            assertNotNull("Expected recall action for '$phrase'", d)
            assertEquals(DoubaoAction.RecallAllHats, d!!.action)
        }
    }

    @Test
    fun parsesSnowballSwipeAndVfxCommands() {
        assertEquals(DoubaoAction.ThrowSnowball(), DoubaoCommandRouter.parse("丢雪球")!!.action)
        assertEquals(DoubaoAction.DressAllInView, DoubaoCommandRouter.parse("全部戴上")!!.action)
        assertEquals(DoubaoAction.SwitchVfxStyle(0), DoubaoCommandRouter.parse("1+2融合特效")!!.action)
        assertEquals(DoubaoAction.SwitchVfxStyle(2), DoubaoCommandRouter.parse("切换极光丝带特效")!!.action)
        assertEquals(DoubaoAction.SwitchVfxStyle(3), DoubaoCommandRouter.parse("星云彗星特效")!!.action)
        assertEquals(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_CAISHEN), DoubaoCommandRouter.parse("换成财神帽")!!.action)
        assertEquals(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_STAR_BEANIE), DoubaoCommandRouter.parse("换星愿帽")!!.action)
        assertEquals(DoubaoAction.SetHatStyle(-1), DoubaoCommandRouter.parse("随机祝福帽")!!.action)
        assertNull(DoubaoCommandRouter.parse("   "))
    }

    @Test
    fun queueEnqueuesAndDrainsFifo() {
        DoubaoCommandRouter.clear()
        assertTrue(DoubaoCommandRouter.enqueueUtterance("帮我改个颜色"))
        assertTrue(DoubaoCommandRouter.enqueueUtterance("收！"))
        assertEquals(DoubaoAction.RecolorGazedHat(-1), DoubaoCommandRouter.poll()?.action)
        assertEquals(DoubaoAction.RecallAllHats, DoubaoCommandRouter.poll()?.action)
        assertNull(DoubaoCommandRouter.poll())
    }
}
