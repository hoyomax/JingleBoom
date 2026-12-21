package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.ui.foundation.gesture.data.InteractionKind
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.cos
import kotlin.math.sin

class SimFrameTest {
    @Test
    fun buffersHaveExpectedLayoutAndDefaults() {
        val input = SimFrame.createInputBuffer()
        val output = SimFrame.createOutputBuffer()
        assertEquals(SimFrame.INPUT_SIZE, input.size)
        assertEquals(SimFrame.OUTPUT_SIZE, output.size)
        assertEquals(6, SimFrame.HAT_COUNT)
        assertEquals(9, SimFrame.STYLE_COUNT)
        assertEquals(9, SimFrame.STYLE_ASSET_URIS.size)
        assertEquals(9, SimFrame.STYLE_NAMES_ZH.size)
        assertEquals(9, SimFrame.STYLE_BLESSINGS_ZH.size)
        assertEquals(9, SimFrame.STYLE_BLESSING_TEX_URIS.size)
        assertEquals(9, SimFrame.STYLE_BAKED_ATLAS_URIS.size)
        assertEquals("奇遇不断", SimFrame.STYLE_BLESSINGS_ZH[SimFrame.STYLE_GOBLIN])
        assertEquals("马到成功", SimFrame.STYLE_BLESSINGS_ZH[SimFrame.STYLE_COWBOY])
        assertEquals("锦鲤附体", SimFrame.STYLE_BLESSINGS_ZH[SimFrame.STYLE_KOI])
        assertEquals("财源广进", SimFrame.STYLE_BLESSINGS_ZH[SimFrame.STYLE_CAISHEN])
        assertTrue(SimFrame.STYLE_BAKED_ATLAS_URIS.all { it != null && it.startsWith("blessings/blessing_flipbook_0") })
        assertEquals("blessings/blessing_flipbook_04.png", SimFrame.STYLE_BAKED_ATLAS_URIS[SimFrame.STYLE_COWBOY])
        assertTrue(SimFrame.STYLE_BLESSINGS_ZH.all { it.length == 4 })
        assertEquals(4, SimFrame.SNOWBALL_COUNT)
        assertEquals(664, SimFrame.OUTPUT_SIZE)
        assertEquals(12, SimFrame.BONE_NAMES.size)
        assertEquals(-1, SimFrame.preferredStyle(output))
        assertTrue(input[SimFrame.IN_HEAD_X].isNaN())
        assertTrue(input[SimFrame.IN_FLOOR_Y].isNaN())
        assertEquals(-1f, output[SimFrame.OUT_FOCUSED_TARGET], 1e-6f)
        assertEquals(-1f, output[SimFrame.OUT_HELD_HAT], 1e-6f)
        assertEquals(-1f, output[SimFrame.OUT_FOCUSED_HAT], 1e-6f)

        for (h in 0 until SimFrame.HAT_COUNT) {
            val base = SimFrame.hatBase(h)
            val expectedVis = if (h < SimFrame.TRAY_SLOTS) 1f else 0f
            assertEquals(expectedVis, output[base + 1], 1e-6f) // initial tray slots visible, pool hidden
            assertEquals(1f, output[base + 9], 1e-6f) // quat w
            assertEquals(1f, output[base + 10], 1e-6f) // scale
            assertTrue(SimFrame.hatColor(output, h) in 0 until SimFrame.COLOR_COUNT)
            for (b in 0 until SimFrame.BONE_COUNT) {
                assertEquals(1f, output[SimFrame.boneBase(h, b) + 6], 1e-6f)
            }
        }
    }

    @Test
    fun forwardVectorMatchesRightHandedNegativeZ() {
        val identity = Quat(0f, 0f, 0f, 1f)
        assertEquals(0f, SimFrame.forwardX(identity), 1e-5f)
        assertEquals(0f, SimFrame.forwardY(identity), 1e-5f)
        assertEquals(-1f, SimFrame.forwardZ(identity), 1e-5f)

        val half = (Math.PI / 4.0).toFloat()
        val yaw90 = Quat(0f, sin(half), 0f, cos(half))
        assertEquals(-1f, SimFrame.forwardX(yaw90), 1e-4f)
        assertEquals(0f, SimFrame.forwardZ(yaw90), 1e-4f)
    }

    @Test
    fun acceptsOnlyNativePinchKinds() {
        assertTrue(SimFrame.acceptsNativePinch(InteractionKind.GazePinch))
        assertTrue(SimFrame.acceptsNativePinch(InteractionKind.DirectPinch))
        assertTrue(SimFrame.acceptsNativePinch(InteractionKind.RayBasedPinch))
        assertFalse(SimFrame.acceptsNativePinch(InteractionKind.Poke))
        assertFalse(SimFrame.acceptsNativePinch(InteractionKind.Pointer))
    }

    @Test
    fun writeTargetAndGazePopulateSlots() {
        val input = SimFrame.createInputBuffer()
        val target = TrackedHead(
            id = 0,
            valid = true,
            inFrame = true,
            position = Vector3(0.2f, 1.65f, -1.8f),
            rotation = Quat(0f, 0f, 0f, 1f),
            headScale = 1.05f,
            confidence = 0.95f
        )
        SimFrame.writeTarget(0, target, input)
        assertEquals(1f, input[SimFrame.IN_TARGETS_BASE], 0f)
        assertEquals(1f, input[SimFrame.IN_TARGETS_BASE + 1], 0f)
        assertEquals(-1.8f, input[SimFrame.IN_TARGETS_BASE + 4], 1e-5f)
        assertEquals(1.05f, input[SimFrame.IN_TARGETS_BASE + 9], 1e-5f)

        SimFrame.writeGaze(Vector3(0f, 1.6f, 0f), Quat(0f, 0f, 0f, 1f), input)
        assertEquals(1f, input[SimFrame.IN_GAZE_VALID], 0f)
        assertEquals(-1f, input[SimFrame.IN_GAZE_DZ], 1e-5f)
    }
}
