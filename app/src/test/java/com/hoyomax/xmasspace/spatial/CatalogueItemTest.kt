package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test

class CatalogueItemTest {
    // Row-major order of the reviewed 6 x 3 Noel_Cards.png, independent of enum order.
    private val cards = listOf(
        "01_Snowman" to "winter/hat_2", "02_Pine" to "winter/hat_1",
        "03_Reindeer" to "winter/hat_3", "04_Clock" to "props/clock",
        "05_Beret" to "winter/hat_7", "06_Gingerbread" to "winter/hat_4",
        "07_Peppermint" to "winter/hat_5", "08_Ice" to "winter/hat_6",
        "09_Surprise" to "winter/hat_8", "10_Apple" to "winter/hat_9",
        "11_Bauble" to "winter/hat_10", "12_Stocking" to "winter/hat_11",
        "13_Chimney" to "winter/hat_12", "14_Snowball" to "props/snow",
        "15_Pig" to "props/pig", "16_Coal" to "props/coal",
        "17_Cookie" to "props/cookie", "18_Roast" to "props/turkey"
    )

    @Test fun everyDecalKeepsItsModelThroughSlotReuseAndLaunch() {
        val out = SimFrame.createDisplayBuffer()
        val input = SimFrame.createInputBuffer(crowd = true)
        val keys = mutableSetOf<Int>()
        for ((label, asset) in cards) {
            val item = requireNotNull(CatalogueItem.fromNoelControl("CTRL_Press_$label")) { label }
            assertTrue(label, keys.add(item.key))
            assertSame(item, CatalogueItem.forKey(item.key))
            val winter = asset.startsWith("winter/")
            assertEquals(winter, item.winter)
            for (slot in 0 until if (winter) SimFrame.HAT_COUNT else SimFrame.SNOWBALL_COUNT) {
                item.bind(out, slot)
                val uri = if (winter) SimFrame.meshUri(SimFrame.meshId(out, slot))
                    else SimFrame.propUri(SimFrame.propId(out, slot))
                assertEquals(label, "asset://$asset.glb", uri)
                val key = if (winter) SimFrame.winterId(out, slot) - 1
                    else SimFrame.WINTER_COUNT + SimFrame.propId(out, slot)
                val aim = LaserAim()
                assertTrue(aim.update(input, GiftPose(), item, false))
                LauncherAim.fireLoad(input, aim, item, slot)
                assertEquals(SimFrame.CMD_FIRE_LOAD, input[SimFrame.IN_COMMAND].toInt())
                assertEquals(label, 10 * key + slot, input[SimFrame.IN_COMMAND_ARG].toInt())
                if (slot == 0) println("${item.noelControl} $key $uri")
            }
        }
        assertEquals((0 until SimFrame.WINTER_COUNT + SimFrame.propNames.size).toSet(), keys)
        assertEquals(keys.size, CatalogueItem.entries.size)
    }

    @Test fun rejectMismatchedOrIncompleteControls() {
        for (name in listOf("CTRL_Press_04_Gingerbread", "CTRL_Press_04", "CTRL_Press_19_Clock",
                "CTRL_Drum_18", "CTRL_Press_00_Snowman", "")) {
            assertNull(name, CatalogueItem.fromNoelControl(name))
        }
    }
}
