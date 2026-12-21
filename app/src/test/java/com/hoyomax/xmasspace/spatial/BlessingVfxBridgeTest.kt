package com.hoyomax.xmasspace.spatial

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class BlessingVfxBridgeTest {

    @Test
    fun tracksWornCountsAndCumulativeBlessingStatsAcrossAllStyles() {
        val tracker = BlessingStatsTracker()
        val out = SimFrame.createOutputBuffer()

        // Land a Caishen Hat (style 8) on slot 3
        val b3 = SimFrame.hatBase(3)
        out[b3 + 0] = SimFrame.HAT_WORN.toFloat()
        out[b3 + 1] = 1f
        out[SimFrame.OUT_HAT_STYLE_BASE + 3] = SimFrame.STYLE_CAISHEN.toFloat()
        out[SimFrame.OUT_EVENT] = SimFrame.EVT_LANDED.toFloat()
        out[SimFrame.OUT_EVENT_HAT] = 3f
        tracker.updateFromSim(out)

        assertEquals(1, tracker.totalWornNow)
        assertEquals(1, tracker.totalBlessedEver)
        assertEquals(1, tracker.wornCountForStyle(SimFrame.STYLE_CAISHEN))
        assertEquals(1, tracker.blessedCountForStyle(SimFrame.STYLE_CAISHEN))
        assertEquals(SimFrame.STYLE_CAISHEN, tracker.lastBlessedStyleId)
        assertEquals("财源广进 · 八方来财", tracker.lastBlessingPhraseZh)
        assertTrue(tracker.compactSummaryZh.contains("财神×1"))

        // Land a Star Beanie (style 6) on slot 4
        val b4 = SimFrame.hatBase(4)
        out[b4 + 0] = SimFrame.HAT_WORN.toFloat()
        out[b4 + 1] = 1f
        out[SimFrame.OUT_HAT_STYLE_BASE + 4] = SimFrame.STYLE_STAR_BEANIE.toFloat()
        out[SimFrame.OUT_EVENT] = SimFrame.EVT_LANDED.toFloat()
        out[SimFrame.OUT_EVENT_HAT] = 4f
        tracker.updateFromSim(out)

        assertEquals(2, tracker.totalWornNow)
        assertEquals(2, tracker.totalBlessedEver)
        assertEquals(1, tracker.wornCountForStyle(SimFrame.STYLE_STAR_BEANIE))
        assertEquals("心想事成 · 星愿成真", tracker.lastBlessingPhraseZh)
        assertTrue(tracker.compactSummaryZh.contains("已送出 2 顶"))
        assertTrue(tracker.compactSummaryZh.contains("星愿×1"))
    }

    @Test
    fun providesDistinctBlessingPhraseForEveryStyle() {
        assertEquals(SimFrame.STYLE_COUNT, BlessingStatsTracker.BLESSING_PHRASES_ZH.size)
        assertEquals(SimFrame.STYLE_COUNT, BlessingStatsTracker.SHORT_STYLE_NAMES_ZH.size)
        val unique = BlessingStatsTracker.BLESSING_PHRASES_ZH.toSet()
        assertEquals(SimFrame.STYLE_COUNT, unique.size)
    }
}
