package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * Snapshot of a tracked person's head crown in Stage coordinates.
 * Produced either by live SpatialML VST Face/Head perception or by solo Demo Practice mode.
 */
data class TrackedHead(
    val id: Int,
    val valid: Boolean,
    val inFrame: Boolean,
    val position: Vector3,
    val rotation: Quat,
    val headScale: Float = 1f,
    val confidence: Float = 1f,
    val timestampNanos: Long = 0L,
    val epoch: Int = 0,
    val outline:Boolean=false,
    val displayOnly:Boolean=false
)

/**
 * Pluggable real-world head perception interface.
 * On-device SpatialML implementations feed exposure-time registered poses
 * (`stagePose = H_capture * D * E_app * inv(E_graph) * graphPose`) here.
 */
interface HeadPerceptionSource {
    val label: String
    fun sample(
        nowNanos: Long,
        headPos: Vector3,
        headRot: Quat,
        outTargets: Array<TrackedHead?>
    )
    fun close() {}
}

/**
 * Enforces camera frustum clipping + stale tracking expiry so hats immediately go
 * out-of-frame whenever the wearer steps out of the PICO Space Pro VST view.
 */
internal object HeadVisibilityGate {
    // Full PICO Space Pro display half-FOV (~53 deg horiz, ~46 deg vert) so glancing sideways never blinks worn hats out!
    private const val MAX_TAN_X = 1.32f
    private const val MAX_TAN_Y = 1.05f
    private const val MIN_DEPTH_M = 0.35f
    private const val MAX_DEPTH_M = 5.50f
    const val MAX_STALE_NANOS = 220_000_000L

    fun isInCameraFov(headPos: Vector3, headRot: Quat, targetPos: Vector3): Boolean {
        val relX = targetPos.x - headPos.x
        val relY = targetPos.y - headPos.y
        val relZ = targetPos.z - headPos.z

        // Transform world delta into HMD local space using conjugate(headRot)
        val qx = -headRot.x
        val qy = -headRot.y
        val qz = -headRot.z
        val qw = headRot.w

        val tx = 2f * (qy * relZ - qz * relY)
        val ty = 2f * (qz * relX - qx * relZ)
        val tz = 2f * (qx * relY - qy * relX)

        val lx = relX + qw * tx + (qy * tz - qz * ty)
        val ly = relY + qw * ty + (qz * tx - qx * tz)
        val lz = relZ + qw * tz + (qx * ty - qy * tx)

        // Right-handed HMD camera looks along -Z
        val depth = -lz
        if (depth < MIN_DEPTH_M || depth > MAX_DEPTH_M) return false
        if (abs(lx) > depth * MAX_TAN_X) return false
        if (abs(ly) > depth * MAX_TAN_Y) return false
        return true
    }

    fun applyGate(
        raw: TrackedHead?,
        nowNanos: Long,
        headPos: Vector3,
        headRot: Quat
    ): TrackedHead? {
        if (raw == null || !raw.valid) return null
        val fresh = raw.timestampNanos == 0L || (nowNanos - raw.timestampNanos) <= MAX_STALE_NANOS
        val inFov = fresh && raw.inFrame && isInCameraFov(headPos, headRot, raw.position)
        // Zero-allocation fast path: return raw directly when inFrame state hasn't changed!
        return if (raw.inFrame == inFov) raw else raw.copy(inFrame = inFov)
    }
}

/**
 * Solo practice head targets for testing the full 3-hat pickup -> eye-gaze -> throw ->
 * moving head follow -> out-of-frame hide loop before connecting live SpatialML camera models.
 */
internal class DemoHeadSource : HeadPerceptionSource {
    override val label: String = "演练模式(虚拟测试人物)"
    private var anchorOrigin = Vector3(0f, 1.55f, 0f)
    private var anchorForward = Vector3(0f, 0f, -1f)
    private var anchorBaseYaw = 0f
    private var anchored = false
    var crowd = 0
    private var startNanos = 0L

    fun resetAnchor(headPos: Vector3, headForwardXZ: Vector3) {
        val len = sqrt(headForwardXZ.x * headForwardXZ.x + headForwardXZ.z * headForwardXZ.z)
        anchorOrigin = headPos
        anchorForward = if (len > 0.05f) Vector3(headForwardXZ.x / len, 0f, headForwardXZ.z / len) else Vector3(0f, 0f, -1f)
        anchorBaseYaw = atan2(-anchorForward.x, -anchorForward.z)
        anchored = true
    }

    override fun sample(
        nowNanos: Long,
        headPos: Vector3,
        headRot: Quat,
        outTargets: Array<TrackedHead?>
    ) {
        if (!anchored) {
            resetAnchor(headPos, Vector3(SimFrame.forwardX(headRot), 0f, SimFrame.forwardZ(headRot)))
        }
        if (startNanos == 0L) startNanos = nowNanos
        val t = (nowNanos - startNanos) * 1e-9f

        val fwd = anchorForward
        val rx = -fwd.z
        val rz = fwd.x
        val baseYaw = anchorBaseYaw

        // Leave the two-person practice intact. Diagnostics use a repeatable, wider arc.
        for (i in outTargets.indices) {
            if (i >= (if (crowd > 0) crowd else DEMO_BASE_X.size)) {
                outTargets[i] = null
                continue
            }
            val baseX = if (crowd > 0) (i - (crowd - 1) * .5f) * .54f else DEMO_BASE_X[i]
            val depth = if (crowd > 0) 2.0f + .12f * (i % 2) else DEMO_DEPTH[i]
            val phase = if (crowd > 0) 1.2f * i else DEMO_PHASE[i]
            val swayX = baseX + (if (crowd > 0) .085f else .24f) * sin(t * .75f + phase)
            val bobY = anchorOrigin.y + 0.04f + 0.03f * sin(t * 1.5f + phase)
            val px = anchorOrigin.x + fwd.x * depth + rx * swayX
            val pz = anchorOrigin.z + fwd.z * depth + rz * swayX

            val headYaw = baseYaw + 0.28f * sin(t * 0.9f + phase)
            val half = 0.5f * headYaw
            val rot = Quat(0f, sin(half), 0f, cos(half))

            outTargets[i] = TrackedHead(
                id = i,
                valid = true,
                inFrame = true,
                position = Vector3(px, bobY, pz),
                rotation = rot,
                headScale = 1.0f,
                confidence = 1.0f,
                timestampNanos = nowNanos,
                epoch = -1
            )
        }
    }

    companion object {
        private val DEMO_BASE_X = floatArrayOf(-0.55f, 0.55f)
        private val DEMO_DEPTH = floatArrayOf(1.85f, 1.95f)
        private val DEMO_PHASE = floatArrayOf(0.0f, 1.8f)
    }
}

/**
 * Coordinates active head perception source (live SpatialML hook or Demo practice mode).
 */
internal class HeadTracker {
    private val demoSource = DemoHeadSource()
    private val links=WearLinks()
    private var liveSource: HeadPerceptionSource? = null
    var demoEnabled: Boolean = true
    private var reserveReal = false
    var crowdCount = 0
        set(value) {
            if (field != value) reserveReal = false
            field = value
        }
    var realSampleAge = -1L
        private set
    val targets: Array<TrackedHead?> = arrayOfNulls(SimFrame.MAX_TARGETS)

    val modeLabel: String
        get() = when {
            liveSource != null && !demoEnabled -> liveSource!!.label
            demoEnabled -> demoSource.label
            else -> "真实 MR 空间眼动瞄准"
        }

    fun attachLiveSource(source: HeadPerceptionSource?) {
        liveSource?.close()
        liveSource = source
        if (source != null) demoEnabled = false
    }

    fun recenter(headPos: Vector3, headForwardXZ: Vector3) {
        demoSource.resetAnchor(headPos, headForwardXZ)
    }

    fun update(nowNanos: Long, headPos: Vector3, headRot: Quat, previous:FloatArray?=null) {
        targets.fill(null)
        if (!demoEnabled) liveSource?.sample(nowNanos, headPos, headRot, targets)
        if (demoEnabled || crowdCount > 0) {
            val real = if (crowdCount > 0) targets.firstOrNull { it != null && it.valid && it.inFrame } else null
            realSampleAge = if (real == null) -1L else (nowNanos-real.timestampNanos)/1_000_000L
            demoSource.crowd = crowdCount
            demoSource.sample(nowNanos, headPos, headRot, targets)
            // Diagnostic only. Use one real person plus moving test heads in the other lanes.
            if (real != null && realSampleAge in 0..220) reserveReal = true
            if (reserveReal && crowdCount > 0) targets[crowdCount/2] = real
        }
        // Record an accepted live sample in regular play as well as the crowd trial.
        if(crowdCount==0)realSampleAge=-1L
        for (i in targets.indices) {
            val visible=HeadVisibilityGate.applyGate(targets[i],nowNanos,headPos,headRot)
            targets[i]=visible
        }
        if(crowdCount==0 && !demoEnabled){
            val extra=(liveSource as? SpatialMLHeadSource)?.silhouettes ?: emptyList()
            links.route(nowNanos,headPos,headRot,targets,extra,previous)
            for(t in targets)if(t!=null && !t.displayOnly && t.inFrame){
                val age=((nowNanos-t.timestampNanos)/1_000_000L).coerceAtLeast(0L)
                if(realSampleAge<0 || age<realSampleAge)realSampleAge=age
            }
        }
    }

    fun close() {
        liveSource?.close()
        liveSource = null
    }
}
