package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.hand.HandJoint
import com.pico.spatial.tracking.hand.HandPose
import com.pico.spatial.ui.foundation.gesture.data.InteractionKind

/**
 * Shared zero-allocation flat-buffer ABI between Kotlin Stage host and ARM64 C++17 `libxmas_sim.so`.
 * Every index must stay synchronized with `native/sim_world.h`.
 */
object SimFrame {
    const val TRAY_SLOTS = 3
    const val HAT_COUNT = 6
    const val BASE_TARGETS = 3
    const val MAX_TARGETS = 5
    const val BONE_COUNT = 12
    const val COLOR_COUNT = 6
    const val STYLE_COUNT = 9
    const val WINTER_COUNT = 12
    const val MESH_COUNT = STYLE_COUNT + WINTER_COUNT
    const val WINTER_SINGLE = 200
    const val WINTER_PAIR = 220
    val WINTER_NAMES = listOf("圣诞树", "雪人", "驯鹿", "姜饼人", "拐杖糖", "冰晶温度计",
        "铃铛贝雷", "弹簧礼盒", "苹果糖", "圣诞球", "圣诞袜", "圣诞烟囱")
    const val SNOWBALL_COUNT = 4

    const val STYLE_SANTA = 0
    const val STYLE_FUSHEN = 1
    const val STYLE_GOBLIN = 2
    const val STYLE_TIGER = 3
    const val STYLE_COWBOY = 4
    const val STYLE_KOI = 5
    const val STYLE_STAR_BEANIE = 6
    const val STYLE_PERSIMMON = 7
    const val STYLE_CAISHEN = 8

    val STYLE_NAMES_ZH: List<String> = listOf(
        "圣诞帽",
        "中式福神帽",
        "奇幻地精帽",
        "中式虎头帽",
        "幸运牛仔帽",
        "锦鲤附体帽",
        "心想事成星愿帽",
        "柿柿如意福果帽",
        "中式财神帽"
    )

    // Voice aliases use the current catalogue. Keep the nine profile IDs stable.
    private val legacyWinter = listOf(11, 3, 1, 2, 10, 6, 7, 9, 8)
    val STYLE_ASSET_URIS = legacyWinter.map { "asset://winter/hat_$it.glb" }

    val STYLE_BLESSINGS_ZH: List<String> = listOf(
        "圣诞快乐",
        "福星高照",
        "奇遇不断",
        "虎虎生威",
        "马到成功",
        "锦鲤附体",
        "心想事成",
        "事事如意",
        "财源广进"
    )

    val STYLE_BLESSING_TEX_URIS: List<String> = listOf(
        "blessings/blessing_flipbook_00.png",
        "blessings/blessing_flipbook_01.png",
        "blessings/blessing_flipbook_02.png",
        "blessings/blessing_flipbook_03.png",
        "blessings/blessing_flipbook_04.png",
        "blessings/blessing_flipbook_05.png",
        "blessings/blessing_flipbook_06.png",
        "blessings/blessing_flipbook_07.png",
        "blessings/blessing_flipbook_08.png"
    )

    /** Baked 8x8 64-frame 100% pure-particle (27,620 simulated particles) flipbook atlas URI per style. */
    val STYLE_BAKED_ATLAS_URIS: List<String?> = listOf(
        "blessings/blessing_flipbook_00.png",
        "blessings/blessing_flipbook_01.png",
        "blessings/blessing_flipbook_02.png",
        "blessings/blessing_flipbook_03.png",
        "blessings/blessing_flipbook_04.png",
        "blessings/blessing_flipbook_05.png",
        "blessings/blessing_flipbook_06.png",
        "blessings/blessing_flipbook_07.png",
        "blessings/blessing_flipbook_08.png"
    )

    const val BAKED_ATLAS_COLS = 8
    const val BAKED_ATLAS_ROWS = 8
    const val BAKED_ATLAS_FRAMES = BAKED_ATLAS_COLS * BAKED_ATLAS_ROWS
    const val BAKED_ATLAS_CELL_W = 512
    const val BAKED_ATLAS_CELL_H = 256
    const val BAKED_ATLAS_DURATION = 4.0f

    val COLOR_NAMES_ZH: List<String> = listOf(
        "圣诞红",
        "松林绿",
        "极光蓝",
        "浆果紫",
        "琥珀金",
        "糖果粉"
    )

    val BONE_NAMES: List<String> = listOf(
        "hat_root",
        "brim_front",
        "brim_back",
        "brim_left",
        "brim_right",
        "crown_01",
        "crown_02",
        "crown_03",
        "tail_01",
        "tail_02",
        "tail_03",
        "pom_pom"
    )

    // Input layout (128 floats)
    const val INPUT_SIZE = 128
    const val HAND_STRIDE = 36
    const val IN_LEFT_HAND = 0
    const val IN_RIGHT_HAND = 36
    const val IN_HEAD_X = 72
    const val IN_HEAD_Y = 73
    const val IN_HEAD_Z = 74
    const val IN_FWD_X = 75
    const val IN_FWD_Z = 76
    const val IN_COMMAND = 77
    const val IN_IMMERSION = 78
    const val IN_INTERRUPTED = 79
    const val IN_FLOOR_Y = 80
    const val IN_GAZE_OX = 81
    const val IN_GAZE_OY = 82
    const val IN_GAZE_OZ = 83
    const val IN_GAZE_DX = 84
    const val IN_GAZE_DY = 85
    const val IN_GAZE_DZ = 86
    const val IN_GAZE_VALID = 87
    const val IN_TARGETS_BASE = 88
    const val IN_TARGET_STRIDE = 11
    // The original 128 values and all output indices remain unchanged.
    const val IN_EPOCHS = INPUT_SIZE + (MAX_TARGETS - BASE_TARGETS) * IN_TARGET_STRIDE
    const val CROWD_INPUT_SIZE = IN_EPOCHS + MAX_TARGETS
    fun targetBase(i: Int) = if (i < BASE_TARGETS) IN_TARGETS_BASE + i * IN_TARGET_STRIDE
        else INPUT_SIZE + (i - BASE_TARGETS) * IN_TARGET_STRIDE
    const val IN_COMMAND_ARG = 121
    const val IN_CONTACT_SLOT = 123
    const val IN_CONTACT_METERS = 124
    const val IN_PROP_READY = 125
    const val PROP_READY_MARKER = 64
    const val IN_GAZE_HIT_DIST = 122

    // Commands
    const val CMD_NONE = 0
    const val CMD_RECALL_ALL = 1
    const val CMD_RECENTER = 2
    const val CMD_THROW_HAT = 3
    const val CMD_RECOLOR_HAT = 4
    const val CMD_SWIPE_DRESS_ALL = 5
    const val CMD_THROW_SNOWBALL = 6
    const val CMD_SET_STYLE = 7
    const val CMD_FIRE_HAT = 8
    const val CMD_FIRE_PROP = 9
    const val CMD_FIRE_LOAD = 10  // arg = 10 * catalogue key + grasp slot
    // Launcher commands only. The deck consumes both hands first and invalidates
    // their native gesture channels. Reuse the two inactive tip vectors for the ray.
    const val IN_LAUNCH_RAY = IN_RIGHT_HAND + 1
    const val IN_LAUNCH_RANGE = IN_LAUNCH_RAY + 6
    const val IN_LAUNCH_TARGET = 126 // 0 legacy, -1 miss, -2 first exposure pending, >0 slot+1
    const val AWAIT_HEAD = -2f
    const val IN_LAUNCH_EPOCH = 127

    // Hat states
    const val HAT_HIDDEN = -1
    const val HAT_FLOATING = 0
    const val HAT_HELD = 1
    const val HAT_FLYING = 2
    const val HAT_WORN = 3
    const val HAT_BURST = 4

    // Snowball states
    const val SNOW_INACTIVE = 0
    const val SNOW_FLYING = 1
    const val SNOW_IMPACTED = 2
    const val SNOW_HELD = 3
    const val SNOW_FLOATING = 4

    // Events
    const val EVT_NONE = 0
    const val EVT_ANCHORED = 1
    const val EVT_GRABBED = 2
    const val EVT_LAUNCHED = 3
    const val EVT_LANDED = 4
    const val EVT_RECALLED = 5
    const val EVT_RECENTERED = 6
    const val EVT_REPLENISHED = 7
    const val EVT_RECOLORED = 8
    const val EVT_SWIPE_ALL = 9
    const val EVT_SNOWBALL_THROWN = 10
    const val EVT_SNOWBALL_HIT = 11
    const val EVT_STYLE_CHANGED = 12

    // Output layout (664 floats)
    const val OUT_HEADER_SIZE = 32
    const val OUT_HAT_HEADER = 12
    const val OUT_BONE_STRIDE = 7
    const val OUT_HAT_STRIDE = OUT_HAT_HEADER + BONE_COUNT * OUT_BONE_STRIDE // 96
    const val OUT_SNOWBALL_BASE = OUT_HEADER_SIZE + HAT_COUNT * OUT_HAT_STRIDE // 608
    const val OUT_SNOWBALL_STRIDE = 12
    const val OUT_HAT_STYLE_BASE = OUT_SNOWBALL_BASE + SNOWBALL_COUNT * OUT_SNOWBALL_STRIDE // 656
    const val OUT_PREFERRED_STYLE = OUT_HAT_STYLE_BASE + HAT_COUNT // 662
    const val OUT_WINTER_IDS = OUT_PREFERRED_STYLE + 1 // six packed nibbles, exactly representable as a float
    const val OUTPUT_SIZE = OUT_PREFERRED_STYLE + 2 // 664

    const val OUT_CALIBRATED = 0
    const val OUT_ANCHOR_X = 1
    const val OUT_ANCHOR_Y = 2
    const val OUT_ANCHOR_Z = 3
    const val OUT_ANCHOR_QX = 4
    const val OUT_ANCHOR_QY = 5
    const val OUT_ANCHOR_QZ = 6
    const val OUT_ANCHOR_QW = 7
    const val OUT_CLOCK = 8
    const val OUT_SUBSTEPS = 9
    const val OUT_FOCUSED_TARGET = 10
    const val OUT_HELD_HAT = 11
    const val OUT_HAND_MASK = 12
    const val OUT_FLOOR_Y = 13
    const val OUT_WORN_COUNT = 14
    const val OUT_EVENT = 15
    const val OUT_EVENT_HAT = 16
    const val OUT_REPLENISH_HAT = 17
    const val OUT_HAT_COLOR_BASE = 18
    const val OUT_HAT_MAGIC_BASE = 24
    const val OUT_FOCUSED_HAT = 30
    const val OUT_GESTURE_FLAGS = 31

    fun hatBase(hatIndex: Int): Int = OUT_HEADER_SIZE + hatIndex * OUT_HAT_STRIDE
    fun boneBase(hatIndex: Int, boneIndex: Int): Int =
        hatBase(hatIndex) + OUT_HAT_HEADER + boneIndex * OUT_BONE_STRIDE
    fun snowballBase(snowballIndex: Int): Int =
        OUT_SNOWBALL_BASE + snowballIndex * OUT_SNOWBALL_STRIDE
    fun hatColor(output: FloatArray, hatIndex: Int): Int =
        output[OUT_HAT_COLOR_BASE + hatIndex].toInt().coerceIn(0, COLOR_COUNT - 1)
    // Order is shared with the right ring's native catalogue. Four independent
    // simulation slots address six loaded models, even after leaving the ring.
    val propNames = listOf("snow", "pig", "clock", "coal", "cookie", "turkey")
    fun propUri(id: Int) = "asset://props/${propNames[id]}.glb"
    fun propId(output: FloatArray, slot: Int): Int =
        (output[OUT_GESTURE_FLAGS].toInt() ushr (8 + 3 * slot)) and 7
    fun propRotation(output: FloatArray, slot: Int): Quat {
        val base = snowballBase(slot)
        val x = output[base + 9]
        val y = output[base + 10]
        val z = output[base + 11]
        return Quat(x, y, z, kotlin.math.sqrt((1f - x*x - y*y - z*z).coerceAtLeast(0f)))
    }
    fun hatStyle(output: FloatArray, hatIndex: Int): Int =
        (output[OUT_HAT_STYLE_BASE + hatIndex].toInt() and 15).coerceIn(0, STYLE_COUNT - 1)
    // Keep the four-bit winter mesh and the 664-float native layout intact.
    fun hoodProp(output: FloatArray, slot: Int): Int {
        val prop=output[OUT_HAT_STYLE_BASE+slot].toInt() ushr 4
        return if (prop in 1..5) prop else 0
    }
    private val hoodNames=arrayOf("", "金猪存钱罐", "冰冻闹钟", "幸运煤球", "姜饼砖", "圣诞火鸡")
    fun wearableName(output: FloatArray, slot:Int):String {
        val prop=hoodProp(output,slot)
        return if(prop>0) hoodNames[prop]+"头套" else meshName(meshId(output,slot))
    }
    fun winterId(output: FloatArray, slot: Int): Int =
        ((output[OUT_WINTER_IDS].toInt() ushr (slot * 4)) and 15).takeIf { it <= WINTER_COUNT } ?: 0
    fun meshId(output: FloatArray, slot: Int): Int {
        val id = winterId(output, slot)
        return if (id == 0) hatStyle(output, slot) else STYLE_COUNT + id - 1
    }
    fun meshName(id: Int) = if (id < STYLE_COUNT) STYLE_NAMES_ZH[id] else WINTER_NAMES[id - STYLE_COUNT]
    fun meshUri(id: Int) = if (id < STYLE_COUNT) STYLE_ASSET_URIS[id] else "asset://winter/hat_${id - STYLE_COUNT + 1}.glb"
    fun nextTray(current: Int): Int = when (current) {
        in WINTER_PAIR until WINTER_PAIR + 5 -> current + 1
        WINTER_PAIR + 5 -> -1
        in WINTER_SINGLE until WINTER_SINGLE + WINTER_COUNT -> WINTER_PAIR + ((current - WINTER_SINGLE) / 2 + 1) % 6
        else -> WINTER_PAIR
    }
    fun preferredStyle(output: FloatArray): Int =
        output[OUT_PREFERRED_STYLE].toInt()
    fun preferredStyleLabelZh(pref: Int): String = when {
        pref in WINTER_PAIR until WINTER_PAIR + 6 -> {
            val i = (pref - WINTER_PAIR) * 2
            "${WINTER_NAMES[i]} · ${WINTER_NAMES[i + 1]}"
        }
        pref in WINTER_SINGLE until WINTER_SINGLE + WINTER_COUNT -> WINTER_NAMES[pref - WINTER_SINGLE]
        pref == STYLE_SANTA -> "经典红圣诞帽"
        pref == STYLE_GOBLIN -> "奇幻绿精灵帽"
        pref in 0 until STYLE_COUNT -> STYLE_NAMES_ZH[pref]
        else -> WINTER_NAMES.first()
    }
    fun hatMagic(output: FloatArray, hatIndex: Int): Float =
        output[OUT_HAT_MAGIC_BASE + hatIndex].coerceIn(0f, 1f)

    fun createInputBuffer(crowd: Boolean = false): FloatArray = FloatArray(if (crowd) CROWD_INPUT_SIZE else INPUT_SIZE).apply {
        this[IN_HEAD_X] = Float.NaN
        this[IN_HEAD_Y] = Float.NaN
        this[IN_HEAD_Z] = Float.NaN
        this[IN_FLOOR_Y] = Float.NaN
        this[IN_GAZE_HIT_DIST] = Float.NaN
    }

    // Optional catalogue transforms follow the original simulation frame.
    const val DISPLAY_SIZE = OUTPUT_SIZE + (WINTER_COUNT + 6) * 8
    fun createDisplayBuffer(): FloatArray = createOutputBuffer().copyOf(DISPLAY_SIZE)
    fun createOutputBuffer(): FloatArray = FloatArray(OUTPUT_SIZE).apply {
        this[OUT_ANCHOR_QW] = 1f
        this[OUT_FOCUSED_TARGET] = -1f
        this[OUT_HELD_HAT] = -1f
        this[OUT_EVENT_HAT] = -1f
        this[OUT_REPLENISH_HAT] = -1f
        this[OUT_FOCUSED_HAT] = -1f
        for (i in 0 until HAT_COUNT) {
            val h = hatBase(i)
            this[h + 0] = if (i < TRAY_SLOTS) HAT_FLOATING.toFloat() else HAT_HIDDEN.toFloat()
            this[h + 1] = if (i < TRAY_SLOTS) 1f else 0f
            this[h + 2] = -1f
            this[h + 9] = 1f
            this[h + 10] = 1f
            this[OUT_HAT_COLOR_BASE + i] = (i % COLOR_COUNT).toFloat()
            this[OUT_HAT_STYLE_BASE + i] = when (i) {
                0 -> STYLE_CAISHEN.toFloat()
                2 -> STYLE_STAR_BEANIE.toFloat()
                else -> STYLE_SANTA.toFloat()
            }
            for (b in 0 until BONE_COUNT) {
                this[boneBase(i, b) + 6] = 1f
            }
        }
        this[OUT_PREFERRED_STYLE] = -1f
    }

    /** Right-handed -Z forward vector of a quaternion. */
    fun forwardX(q: Quat): Float = -2f * (q.x * q.z + q.w * q.y)
    fun forwardY(q: Quat): Float = -2f * (q.y * q.z - q.w * q.x)
    fun forwardZ(q: Quat): Float = 2f * (q.x * q.x + q.y * q.y) - 1f

    /** Only accept PICO native pinch taps (consistent with AirHoops). */
    fun acceptsNativePinch(kind: InteractionKind): Boolean = when (kind) {
        InteractionKind.GazePinch,
        InteractionKind.DirectPinch,
        InteractionKind.RayBasedPinch -> true
        else -> false
    }

    fun writeGaze(origin: Vector3?, rotation: Quat?, buffer: FloatArray) {
        if (origin == null || rotation == null) {
            buffer[IN_GAZE_VALID] = 0f
            return
        }
        val dx = forwardX(rotation)
        val dy = forwardY(rotation)
        val dz = forwardZ(rotation)
        if (!origin.x.isFinite() || !dx.isFinite() || !dy.isFinite() || !dz.isFinite()) {
            buffer[IN_GAZE_VALID] = 0f
            return
        }
        buffer[IN_GAZE_OX] = origin.x
        buffer[IN_GAZE_OY] = origin.y
        buffer[IN_GAZE_OZ] = origin.z
        buffer[IN_GAZE_DX] = dx
        buffer[IN_GAZE_DY] = dy
        buffer[IN_GAZE_DZ] = dz
        buffer[IN_GAZE_VALID] = 1f
    }

    fun clearTargets(buffer: FloatArray) {
        for (i in 0 until (if (buffer.size >= CROWD_INPUT_SIZE) MAX_TARGETS else BASE_TARGETS)) {
            val base = targetBase(i)
            buffer[base] = 0f
            buffer[base + 1] = 0f
        }
    }

    fun writeTarget(slot: Int, target: TrackedHead?, buffer: FloatArray) {
        if (slot !in 0 until MAX_TARGETS || (slot >= BASE_TARGETS && buffer.size < CROWD_INPUT_SIZE)) return
        val base = targetBase(slot)
        if (buffer.size >= CROWD_INPUT_SIZE) buffer[IN_EPOCHS + slot] = target?.epoch?.toFloat() ?: 0f
        if (target == null || !target.valid || target.displayOnly) {
            buffer[base] = 0f
            buffer[base + 1] = 0f
            return
        }
        buffer[base + 0] = 1f
        buffer[base + 1] = if (target.inFrame) 1f else 0f
        buffer[base + 2] = target.position.x
        buffer[base + 3] = target.position.y
        buffer[base + 4] = target.position.z
        buffer[base + 5] = target.rotation.x
        buffer[base + 6] = target.rotation.y
        buffer[base + 7] = target.rotation.z
        buffer[base + 8] = target.rotation.w
        buffer[base + 9] = target.headScale
        buffer[base + 10] = target.confidence
    }

    private fun writeHandJoint(
        hand: HandPose,
        root: Entity,
        buffer: FloatArray,
        offset: Int,
        joint: HandJoint.Index,
        slot: Int
    ) {
        val p = root.convertPositionFrom(hand[joint].position, null)
        buffer[offset + slot] = p.x
        buffer[offset + slot + 1] = p.y
        buffer[offset + slot + 2] = p.z
    }

    /** Pack a tracked hand skeleton into the 36-float native HandSnapshot layout (zero closure allocations). */
    fun writeHand(hand: HandPose?, root: Entity, buffer: FloatArray, offset: Int) {
        buffer[offset] = 0f
        if (hand == null) return

        writeHandJoint(hand, root, buffer, offset, HandJoint.Index.THUMB_TIP, 1)
        writeHandJoint(hand, root, buffer, offset, HandJoint.Index.INDEX_TIP, 4)
        writeHandJoint(hand, root, buffer, offset, HandJoint.Index.MIDDLE_TIP, 7)

        val palmRot = root.convertRotationFrom(hand[HandJoint.Index.PALM].rotation, null)
        buffer[offset + 10] = palmRot.x
        buffer[offset + 11] = palmRot.y
        buffer[offset + 12] = palmRot.z
        buffer[offset + 13] = palmRot.w
        writeHandJoint(hand, root, buffer, offset, HandJoint.Index.PALM, 14)
        buffer[offset + 17] = 1f

        for (k in 1..16) {
            if (!buffer[offset + k].isFinite()) return
        }
        val normSq = palmRot.x * palmRot.x + palmRot.y * palmRot.y +
            palmRot.z * palmRot.z + palmRot.w * palmRot.w
        if (normSq < 0.90f) return

        writeHandJoint(hand, root, buffer, offset, HandJoint.Index.WRIST, 18)
        writeHandJoint(hand, root, buffer, offset, HandJoint.Index.MIDDLE_PROXIMAL, 21)
        writeHandJoint(hand, root, buffer, offset, HandJoint.Index.INDEX_PROXIMAL, 24)
        writeHandJoint(hand, root, buffer, offset, HandJoint.Index.LITTLE_PROXIMAL, 27)
        writeHandJoint(hand, root, buffer, offset, HandJoint.Index.RING_TIP, 30)
        writeHandJoint(hand, root, buffer, offset, HandJoint.Index.LITTLE_TIP, 33)

        for (k in 18..35) {
            if (!buffer[offset + k].isFinite()) return
        }
        buffer[offset] = 1f
    }
}
