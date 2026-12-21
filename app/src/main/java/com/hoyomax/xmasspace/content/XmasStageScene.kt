package com.hoyomax.xmasspace.content

import android.content.Context
import android.util.Log
import androidx.compose.ui.semantics.CustomAccessibilityAction
import com.hoyomax.xmasspace.spatial.BlessingStatsTracker
import com.hoyomax.xmasspace.spatial.VolumeFx
import com.hoyomax.xmasspace.spatial.LeftDeck
import com.hoyomax.xmasspace.spatial.RoomPlanes
import com.hoyomax.xmasspace.spatial.DoubaoAction
import com.hoyomax.xmasspace.spatial.DoubaoCommandRouter

import com.hoyomax.xmasspace.spatial.ProceduralMeshes
import com.hoyomax.xmasspace.spatial.SantaHatRig
import com.hoyomax.xmasspace.spatial.WinterMotion
import com.hoyomax.xmasspace.spatial.SimFrame
import com.hoyomax.xmasspace.spatial.SnowballSystem
import com.hoyomax.xmasspace.spatial.StageLoad
import com.hoyomax.xmasspace.spatial.TrackedHead

import com.pico.spatial.core.container.SpatialViewContent
import com.pico.spatial.core.ecs.AccessibilityComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.event.AnimationEvents
import com.pico.spatial.core.lifecycle.Cancellable
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.ui.foundation.content.setAccessibilityActions

/**
 * Spatial scene managing:
 * - Snap-activated launcher and Noel selector, six pooled hat slots.
 * - Volume04 streams one atlas for flying hats and two meshes for impacts and glows.
 * - Official PICO OS 6 `AccessibilityComponent` + `setAccessibilityActions` for Doubao / AI control
 * - Subtle head rings in solo Demo Practice mode only
 * - SpatialUI HUD anchor
 */
internal class XmasStageScene private constructor(
    private val stageRoot: Entity,
    private val loader: StageLoad,
    private val hats: Array<SantaHatRig>,
    private val volumeFx: VolumeFx,
    private val snowballSystem: SnowballSystem,
    private val demoMarkers: Array<Entity>,
    private val hudAnchor: Entity
) {
    private val deck = LeftDeck(stageRoot)
    private val previews=if(com.hoyomax.xmasspace.BuildConfig.HAND_PREVIEW)
        arrayOf("Left","Right").map{com.hoyomax.xmasspace.spatial.LoaderGlove(stageRoot,it)}
        else emptyList()
    val hasPreviews get()=previews.isNotEmpty() && previews.all{it.ready}
    fun previewHands(data:com.pico.spatial.tracking.hand.HandTrackingData?,input:FloatArray?) {
        if(previews.isEmpty())return
        previews[0].update(data?.left,input!=null && input[SimFrame.IN_LEFT_HAND]>.5f)
        previews[1].update(data?.right,input!=null && input[SimFrame.IN_RIGHT_HAND]>.5f)
    }
    val openingActive get() = deck.openingActive
    val hasStarted get()=deck.hasStarted
    val hiddenKeys get()=deck.hiddenKeys
    val wheelMoving get()=deck.wheelMoving
    fun startGame()=deck.startGame()
    fun interruptHold()=deck.interruptHold()
    fun skipOpeningForTrial() = deck.skipIntro()
    val blessingStats = BlessingStatsTracker()
    var effectsEnabled: Boolean
        get() = volumeFx.enabled
        set(value) { volumeFx.enabled = value }
    var volumeNanos = 0L
        private set
    private val demoTransforms = Array(demoMarkers.size) { TransformComponent() }
    private val hudAnchorTransform = TransformComponent()
    private var lastAnchorX = Float.NaN
    private var lastAnchorY = Float.NaN
    private var lastAnchorZ = Float.NaN
    private var lastAnchorQy = Float.NaN
    private var hudAttached = false
    private var postAnimSub: Cancellable? = null
    private var postAnimBound = false

    init {
        demoMarkers.forEachIndexed { idx, marker ->
            marker.components.set(demoTransforms[idx])
            marker.enabled = false
            stageRoot.addChild(marker)
        }

        hudAnchor.components.set(hudAnchorTransform)
        stageRoot.addChild(hudAnchor)

        hats.forEach { hat ->
            val a11y = AccessibilityComponent(
                label = "圣诞帽 ${hat.hatIndex + 1}",
                value = "空中漂浮"
            ).apply {
                isAccessibilityElement = true
            }
            hat.root.components.set(a11y)
            hat.bindAccessibility(a11y)
            stageRoot.addChild(hat.root)
        }
    }

    fun attachHud(hudEntity: Entity?) {
        if (hudEntity == null || hudAttached) return
        val transform = hudEntity.components[TransformComponent::class.java]
            ?: TransformComponent().also { hudEntity.components.set(it) }
        transform.setPosition(Vector3(0.58f, 1.28f, -0.95f))
        transform.setQuaternion(Quat(0f, -0.24f, 0f, 0.9708f))
        hudAnchor.addChild(hudEntity)
        hudAttached = true
    }

    /**
     * Publish official PICO Spatial SDK 6.3.4 3D Accessibility semantic actions on all 6 hats
     * using literal semantic IDs so Doubao / PICO OS 6 spatial AI can inspect and command every hat.
     */
    fun bindSpatialAccessibility(viewContent: SpatialViewContent) {
        fun registerHat(entity: Entity, semanticId: String, hatIndex: Int) {
            viewContent.setAccessibilityActions(entity = entity, semanticId = semanticId) {
                onClick(label = "帮我改个颜色") {
                    DoubaoCommandRouter.enqueueAction(
                        DoubaoAction.RecolorGazedHat(hatIndex),
                        "帮我改个颜色",
                        "豆包：已为圣诞帽 #${hatIndex + 1} 随机换色 ✨"
                    )
                    true
                }
                customActions = listOf(
                    CustomAccessibilityAction("帮我改个颜色") {
                        DoubaoCommandRouter.enqueueAction(
                            DoubaoAction.RecolorGazedHat(hatIndex),
                            "帮我改个颜色",
                            "豆包：已为圣诞帽 #${hatIndex + 1} 随机换色 ✨"
                        )
                        true
                    },
                    CustomAccessibilityAction("帽子收回") {
                        DoubaoCommandRouter.enqueueAction(
                            DoubaoAction.RecallAllHats,
                            "帽子收回",
                            "豆包：全部圣诞帽已收回 ✨"
                        )
                        true
                    },
                    CustomAccessibilityAction("收") {
                        DoubaoCommandRouter.enqueueAction(
                            DoubaoAction.RecallAllHats,
                            "收！",
                            "豆包：全部圣诞帽已收回 ✨"
                        )
                        true
                    }
                )
            }
        }
        registerHat(hats[0].root, "xmas.hat.0", 0)
        registerHat(hats[1].root, "xmas.hat.1", 1)
        registerHat(hats[2].root, "xmas.hat.2", 2)
        registerHat(hats[3].root, "xmas.hat.3", 3)
        registerHat(hats[4].root, "xmas.hat.4", 4)
        registerHat(hats[5].root, "xmas.hat.5", 5)
    }

    // Legacy style shortcuts now enable the per-item effects.
    fun setVfxStyle(index: Int) { effectsEnabled = index >= 0 }
    fun cycleVfxStyle() { effectsEnabled = !effectsEnabled }
    fun vfxStyleLabelZh(): String = if (effectsEnabled) "立体祝福" else "已关闭"

    fun bindAnimationPostUpdate() {
        if (postAnimBound) return
        val scene = stageRoot.scene ?: return
        postAnimSub = scene.subscribe(AnimationEvents.PostSystemUpdate::class.java) {
            for (hat in hats) {
                hat.flushSkeletonPose()
            }
            snowballSystem.flushPropPose()
            deck.post()
        }
        postAnimBound = true
    }

    fun findHatIndex(entity: Entity?): Int {
        for (hat in hats) {
            if (hat.ownsEntity(entity)) return hat.hatIndex
        }
        return -1
    }

    /** Sample the displayed mesh before advancing the simulation. */
    fun sampleHand(input: FloatArray, previous: FloatArray, dt: Float = 1f/90f, room: RoomPlanes? = null) {
        input[SimFrame.IN_PROP_READY] = snowballSystem.readyMask.toFloat()
        input[SimFrame.IN_CONTACT_SLOT] = -1f
        input[SimFrame.IN_CONTACT_METERS] = Float.MAX_VALUE
        if (deck.before(input,previous,dt,hats,room)) return
        for (hat in hats) hat.hand.sample(input, previous, hat.motion, hat.renderedMesh)
    }

    fun attachDeckAudio(audio: com.hoyomax.xmasspace.spatial.StageAudio) {
        deck.attachAudio(audio)
        volumeFx.audio=audio
    }
    fun publishDeck(output: FloatArray) = deck.after(output)

    fun applyFrame(
        output: FloatArray,
        targets: Array<TrackedHead?>,
        showDemoMarkers: Boolean,
        playerHeadPos: Vector3,
        playerHeadRot: Quat
    ) {
        if (!postAnimBound) bindAnimationPostUpdate()

        // Dirty-checked HUD anchor update (only writes ECS transform on calibration or recenter!)
        if (output[SimFrame.OUT_CALIBRATED] > 0.5f) {
            val ax = output[SimFrame.OUT_ANCHOR_X]
            val ay = output[SimFrame.OUT_ANCHOR_Y]
            val az = output[SimFrame.OUT_ANCHOR_Z]
            val aqy = output[SimFrame.OUT_ANCHOR_QY]
            if (ax != lastAnchorX || ay != lastAnchorY || az != lastAnchorZ || aqy != lastAnchorQy) {
                lastAnchorX = ax; lastAnchorY = ay; lastAnchorZ = az; lastAnchorQy = aqy
                hudAnchorTransform.setPosition(Vector3(ax, ay, az))
                hudAnchorTransform.setQuaternion(
                    Quat(
                        output[SimFrame.OUT_ANCHOR_QX],
                        aqy,
                        output[SimFrame.OUT_ANCHOR_QZ],
                        output[SimFrame.OUT_ANCHOR_QW]
                    )
                )
            }
        }

        val focusedHat = output[SimFrame.OUT_FOCUSED_HAT].toInt()
        // Update all 6 pooled rigged Blessing Hats (9 styles + lazy cache + Star Beanie 3D Halo VFX) + zero-alloc A11y sync
        for (hat in hats) {
            hat.updateFromSim(output, loader, postAnimBound, targets, playerHeadPos)
            hat.syncAccessibility(focusedHat, output)
        }

        blessingStats.updateFromSim(output)
        snowballSystem.stepFromSim(output,targets,hats)
        val beforeVolume = System.nanoTime()
        volumeFx.stepFromSim(output, playerHeadPos, targets)
        volumeNanos = System.nanoTime() - beforeVolume

        // In solo Demo mode, show soft target rings so player knows where virtual test heads stand
        for (i in demoMarkers.indices) {
            val t = targets.getOrNull(i)
            val show = showDemoMarkers && t != null && t.valid && t.inFrame
            if (demoMarkers[i].selfEnabled != show) demoMarkers[i].enabled = show
            if (show) {
                demoTransforms[i].setPosition(Vector3(t.position.x, t.position.y - 0.04f, t.position.z))
                demoTransforms[i].setQuaternion(t.rotation)
            }
        }
    }

    fun close() {
        postAnimSub?.cancel()
        postAnimSub = null
        postAnimBound = false
        previews.forEach { it.close() }
        deck.close()
        volumeFx.close()
        snowballSystem.close()
        hats.forEach { it.close() }
        demoMarkers.forEach { it.removeFromParent() }
        hudAnchor.removeFromParent()
    }

    companion object {
        private const val TAG = "XmasSpace"

        fun create(context: Context, stageRoot: Entity, load: StageLoad): XmasStageScene {
            val hats = Array(SimFrame.HAT_COUNT) { idx -> SantaHatRig(idx, stageRoot) }
            load.prepare(
                create = { WinterMotion(context.assets) },
                attach = { data -> hats.forEach { it.motion = data } }
            )
            val volumeFx = VolumeFx(stageRoot, context.assets)
            val snowballSystem = SnowballSystem(stageRoot)
            val demoMarkers = Array(SimFrame.MAX_TARGETS) { idx ->
                Entity().apply { setName("xmas_demo_head_marker_$idx") }
            }
            val hudAnchor = Entity().apply { setName("xmas_hud_anchor") }

            val scene = XmasStageScene(stageRoot, load, hats, volumeFx, snowballSystem, demoMarkers, hudAnchor)

            // The dispenser requests only the selected style.
            hats.forEach { it.root.enabled=false }
            scene.previews.forEach { it.load(load) }
            scene.deck.load(context.assets,load)
            volumeFx.attachMeshes(load)
            snowballSystem.attachMeshes(load)

            // Subtle frost-blue silhouette rings for solo demo mode heads
            val demoMat = ProceduralMeshes.pbrMaterial(
                Color4(0.68f, 0.88f, 1.0f, 1f),
                roughness = 0.45f,
                metallic = 0.15f
            )
            load.mesh(
                key = "xmas_demo_head_ring",
                create = { ProceduralMeshes.createFloorRing("xmas_demo_head_ring", innerRadius = 0.095f, outerRadius = 0.110f, segments = 32) }
            ) { mesh ->
                demoMarkers.forEachIndexed { idx, marker ->
                    marker.addChild(ModelEntity(mesh, demoMat).apply { setName("xmas_demo_ring_model_$idx") })
                }
            }

            return scene
        }
    }
}
