package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.ecs.Entity

/**
 * Controls how built-in particles cooperate with custom external VFX plugins.
 * - [BUILTIN_DEFAULT]: Built-in 1+2 fusion magic trails & starbursts (default).
 * - [HYBRID_OVERLAY]: Built-in core VFX + attached custom VFX plugins running together.
 * - [CUSTOM_ONLY]: Mutes built-in flight/landing particle pool (0 draw calls / 0 CPU) so custom VFX owns 100% of the budget.
 */
enum class VfxRenderMode {
    BUILTIN_DEFAULT,
    HYBRID_OVERLAY,
    CUSTOM_ONLY
}

/**
 * Read-only view of real-time hat count statistics & auspicious blessing phrases
 * ("帽子数量统计与祝福语"), ready for custom VFX plugins and SpatialUI overlays.
 */
interface BlessingStatsView {
    val totalWornNow: Int
    val totalBlessedEver: Int
    val lastBlessedStyleId: Int
    val lastBlessingPhraseZh: String
    val compactSummaryZh: String
    fun wornCountForStyle(styleId: Int): Int
    fun blessedCountForStyle(styleId: Int): Int
}

/**
 * Reusable zero-allocation pose & kinematics payload passed into [BlessingVfxPlugin.onEvent].
 */
class VfxAnchorPose {
    var hatIndex: Int = -1
    var styleId: Int = SimFrame.STYLE_SANTA
    var colorId: Int = 0
    var targetIndex: Int = -1
    var state: Int = SimFrame.HAT_HIDDEN
    var x: Float = 0f
    var y: Float = 0f
    var z: Float = 0f
    var qx: Float = 0f
    var qy: Float = 0f
    var qz: Float = 0f
    var qw: Float = 1f
    var scale: Float = 1f
    var tipX: Float = 0f
    var tipY: Float = 0f
    var tipZ: Float = 0f
    var vx: Float = 0f
    var vy: Float = 0f
    var vz: Float = 0f
    var floorY: Float = 0f
    var clock: Float = 0f
    var dt: Float = 0f
}

/**
 * Plug-and-play custom VFX contract for PICO Space Pro (`XmasSpace`).
 * Drop any custom GLB/shader/particle/blessing-banner VFX controller behind this interface
 * and attach via `XmasStageScene.attachCustomVfx(plugin, mode)`.
 */
internal interface BlessingVfxPlugin {
    val id: String
    fun onAttach(stageRoot: Entity, loader: StageLoad) {}
    fun onEvent(eventCode: Int, pose: VfxAnchorPose, stats: BlessingStatsView) {}
    fun onFrame(output: FloatArray, dt: Float, stats: BlessingStatsView) {}
    fun onDetach() {}
}

/**
 * Zero-allocation per-frame tracker of active worn hats, cumulative blessed count per style,
 * and canonical per-hat Chinese blessing phrases.
 */
class BlessingStatsTracker : BlessingStatsView {
    private val wornByStyle = IntArray(SimFrame.STYLE_COUNT)
    private val blessedByStyle = IntArray(SimFrame.STYLE_COUNT)
    private var cachedSummary: String = "等待送出第一顶祝福帽"
    private var summaryDirty: Boolean = false

    override var totalWornNow: Int = 0
        private set
    override var totalBlessedEver: Int = 0
        private set
    override var lastBlessedStyleId: Int = -1
        private set
    override var lastBlessingPhraseZh: String = "捏起祝福帽送给身边的人吧"
        private set
    override val compactSummaryZh: String
        get() {
            if (summaryDirty) {
                cachedSummary = buildSummaryString()
                summaryDirty = false
            }
            return cachedSummary
        }

    override fun wornCountForStyle(styleId: Int): Int =
        if (styleId in 0 until SimFrame.STYLE_COUNT) wornByStyle[styleId] else 0

    override fun blessedCountForStyle(styleId: Int): Int =
        if (styleId in 0 until SimFrame.STYLE_COUNT) blessedByStyle[styleId] else 0

    fun reset() {
        wornByStyle.fill(0)
        blessedByStyle.fill(0)
        totalWornNow = 0
        totalBlessedEver = 0
        lastBlessedStyleId = -1
        lastBlessingPhraseZh = "捏起祝福帽送给身边的人吧"
        cachedSummary = "等待送出第一顶祝福帽"
        summaryDirty = false
    }

    /** Synchronize worn counts and record cumulative landings from the native C++17 flat buffer (zero allocations). */
    fun updateFromSim(output: FloatArray) {
        var wornSum = 0
        wornByStyle.fill(0)
        for (i in 0 until SimFrame.HAT_COUNT) {
            val base = SimFrame.hatBase(i)
            val state = output[base + 0].toInt()
            val visible = output[base + 1] > 0.5f
            if (visible && state == SimFrame.HAT_WORN) {
                val style = SimFrame.hatStyle(output, i)
                wornByStyle[style]++
                wornSum++
            }
        }
        if (wornSum != totalWornNow) {
            totalWornNow = wornSum
        }

        val evt = output[SimFrame.OUT_EVENT].toInt()
        val evtHat = output[SimFrame.OUT_EVENT_HAT].toInt()
        if (evt == SimFrame.EVT_LANDED && evtHat in 0 until SimFrame.HAT_COUNT) {
            val style = SimFrame.hatStyle(output, evtHat)
            blessedByStyle[style]++
            totalBlessedEver++
            lastBlessedStyleId = style
            lastBlessingPhraseZh = blessingPhraseFor(style)
            summaryDirty = true
        }
    }

    private fun buildSummaryString(): String {
        if (totalBlessedEver <= 0) return "等待送出第一顶祝福帽"
        val sb = StringBuilder(64)
        sb.append("已送出 ").append(totalBlessedEver).append(" 顶")
        var shown = 0
        for (s in 0 until SimFrame.STYLE_COUNT) {
            val c = blessedByStyle[s]
            if (c > 0) {
                sb.append(if (shown == 0) " · " else " ")
                sb.append(SHORT_STYLE_NAMES_ZH[s]).append('×').append(c)
                shown++
                if (shown >= 4) break
            }
        }
        return sb.toString()
    }

    companion object {
        val SHORT_STYLE_NAMES_ZH: Array<String> = arrayOf(
            "圣诞",
            "福神",
            "地精",
            "虎头",
            "牛仔",
            "锦鲤",
            "星愿",
            "柿子",
            "财神"
        )

        val BLESSING_PHRASES_ZH: Array<String> = arrayOf(
            "圣诞快乐 · 喜乐常伴",
            "福星高照 · 鸿运当头",
            "奇遇不断 · 惊喜连连",
            "虎虎生威 · 岁岁平安",
            "马到成功 · 好运相随",
            "锦鲤附体 · 好运连连",
            "心想事成 · 星愿成真",
            "事事如意 · 万事顺心",
            "财源广进 · 八方来财"
        )

        fun blessingPhraseFor(styleId: Int): String =
            BLESSING_PHRASES_ZH.getOrElse(styleId) { BLESSING_PHRASES_ZH[0] }
    }
}

/**
 * Lightweight zero-allocation VFX event dispatcher bridging C++17 simulation events
 * to any attached [BlessingVfxPlugin] instances with O(1) idle cost when no plugins are attached.
 */
internal class BlessingVfxBus(
    private val stageRoot: Entity,
    private val loader: StageLoad,
    val stats: BlessingStatsTracker = BlessingStatsTracker()
) {
    private val plugins = ArrayList<BlessingVfxPlugin>(4)
    private val payload = VfxAnchorPose()
    private var lastClock = -1f

    var renderMode: VfxRenderMode = VfxRenderMode.BUILTIN_DEFAULT
        private set

    fun setRenderMode(mode: VfxRenderMode, builtInVfx: MagicTrailVfx?) {
        renderMode = mode
        builtInVfx?.builtInEnabled = (mode != VfxRenderMode.CUSTOM_ONLY)
    }

    fun register(plugin: BlessingVfxPlugin, mode: VfxRenderMode = VfxRenderMode.HYBRID_OVERLAY, builtInVfx: MagicTrailVfx? = null) {
        if (plugins.any { it.id == plugin.id }) return
        plugins.add(plugin)
        plugin.onAttach(stageRoot, loader)
        setRenderMode(mode, builtInVfx)
    }

    fun unregister(pluginId: String) {
        val iter = plugins.iterator()
        while (iter.hasNext()) {
            val p = iter.next()
            if (p.id == pluginId) {
                p.onDetach()
                iter.remove()
            }
        }
    }

    fun stepFromSim(output: FloatArray) {
        val clock = output[SimFrame.OUT_CLOCK]
        val dt = if (lastClock < 0f) 1f / 90f else (clock - lastClock).coerceIn(0f, 0.05f)
        lastClock = clock

        stats.updateFromSim(output)
        if (plugins.isEmpty()) return

        val evt = output[SimFrame.OUT_EVENT].toInt()
        val evtSlot = output[SimFrame.OUT_EVENT_HAT].toInt()
        if (evt != SimFrame.EVT_NONE) {
            populatePayload(output, evt, evtSlot, clock, dt)
            for (i in 0 until plugins.size) {
                plugins[i].onEvent(evt, payload, stats)
            }
        }

        val repHat = output[SimFrame.OUT_REPLENISH_HAT].toInt()
        if (repHat in 0 until SimFrame.HAT_COUNT) {
            populatePayload(output, SimFrame.EVT_REPLENISHED, repHat, clock, dt)
            for (i in 0 until plugins.size) {
                plugins[i].onEvent(SimFrame.EVT_REPLENISHED, payload, stats)
            }
        }

        for (i in 0 until plugins.size) {
            plugins[i].onFrame(output, dt, stats)
        }
    }

    private fun populatePayload(output: FloatArray, evt: Int, slot: Int, clock: Float, dt: Float) {
        payload.clock = clock
        payload.dt = dt
        payload.floorY = output[SimFrame.OUT_FLOOR_Y]
        payload.vx = 0f; payload.vy = 0f; payload.vz = 0f

        if ((evt == SimFrame.EVT_SNOWBALL_THROWN || evt == SimFrame.EVT_SNOWBALL_HIT) &&
            slot in 0 until SimFrame.SNOWBALL_COUNT
        ) {
            val sb = SimFrame.snowballBase(slot)
            payload.hatIndex = slot
            payload.styleId = -1
            payload.colorId = 0
            payload.state = output[sb + 0].toInt()
            payload.targetIndex = output[sb + 1].toInt()
            payload.x = output[sb + 2]; payload.y = output[sb + 3]; payload.z = output[sb + 4]
            payload.vx = output[sb + 5]; payload.vy = output[sb + 6]; payload.vz = output[sb + 7]
            payload.qx = 0f; payload.qy = 0f; payload.qz = 0f; payload.qw = 1f
            payload.scale = output[sb + 8]
            payload.tipX = payload.x; payload.tipY = payload.y; payload.tipZ = payload.z
            return
        }

        if (slot in 0 until SimFrame.HAT_COUNT) {
            val hb = SimFrame.hatBase(slot)
            val stId = SimFrame.hatStyle(output, slot)
            val hx = output[hb + 3]; val hy = output[hb + 4]; val hz = output[hb + 5]
            val qx = output[hb + 6]; val qy = output[hb + 7]; val qz = output[hb + 8]; val qw = output[hb + 9]
            val sc = output[hb + 10]
            payload.hatIndex = slot
            payload.styleId = stId
            payload.colorId = SimFrame.hatColor(output, slot)
            payload.state = output[hb + 0].toInt()
            payload.targetIndex = output[hb + 2].toInt()
            payload.x = hx; payload.y = hy; payload.z = hz
            payload.qx = qx; payload.qy = qy; payload.qz = qz; payload.qw = qw
            payload.scale = sc

            // Rotate style-accurate local peak/tip into stage space
            val lx = TIP_X[stId] * sc; val ly = TIP_Y[stId] * sc; val lz = TIP_Z[stId] * sc
            val tx = 2f * (qy * lz - qz * ly)
            val ty = 2f * (qz * lx - qx * lz)
            val tz = 2f * (qx * ly - qy * lx)
            payload.tipX = hx + lx + qw * tx + (qy * tz - qz * ty)
            payload.tipY = hy + ly + qw * ty + (qz * tx - qx * tz)
            payload.tipZ = hz + lz + qw * tz + (qx * ty - qy * tx)
        } else {
            payload.hatIndex = -1
            payload.styleId = SimFrame.preferredStyle(output)
            payload.colorId = 0
            payload.state = SimFrame.HAT_HIDDEN
            payload.targetIndex = output[SimFrame.OUT_FOCUSED_TARGET].toInt()
            payload.x = output[SimFrame.OUT_ANCHOR_X]
            payload.y = output[SimFrame.OUT_ANCHOR_Y] + 1.45f
            payload.z = output[SimFrame.OUT_ANCHOR_Z]
            payload.qx = 0f; payload.qy = 0f; payload.qz = 0f; payload.qw = 1f
            payload.scale = 1f
            payload.tipX = payload.x; payload.tipY = payload.y; payload.tipZ = payload.z
        }
    }

    fun close() {
        for (i in 0 until plugins.size) {
            plugins[i].onDetach()
        }
        plugins.clear()
    }

    companion object {
        private val TIP_X = floatArrayOf(-0.148f, 0.0f,  0.105f, 0.0f,  0.105f, 0.025f, 0.0f,  0.0f,  0.0f)
        private val TIP_Y = floatArrayOf( 0.186f, 0.205f, 0.265f, 0.155f, 0.165f, 0.255f, 0.210f, 0.215f, 0.165f)
        private val TIP_Z = floatArrayOf(-0.044f, 0.0f, -0.010f, 0.0f, -0.010f, -0.030f, 0.0f,  0.0f,  0.0f)
    }
}
