package com.hoyomax.xmasspace.content

import android.Manifest
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.os.Build
import android.util.Log
import androidx.activity.compose.LocalActivity
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import com.pico.spatial.ui.foundation.gesture.data.InteractionKind
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.CustomAccessibilityAction
import androidx.compose.ui.unit.dp
import androidx.lifecycle.DefaultLifecycleObserver
import androidx.lifecycle.LifecycleOwner
import com.hoyomax.xmasspace.BuildConfig
import com.hoyomax.xmasspace.R
import com.hoyomax.xmasspace.spatial.DoubaoAction
import com.hoyomax.xmasspace.spatial.DoubaoCommandRouter
import com.hoyomax.xmasspace.spatial.HandFrames
import com.hoyomax.xmasspace.spatial.StageHands
import com.hoyomax.xmasspace.spatial.HandFreshness
import com.hoyomax.xmasspace.spatial.HeadTracker
import com.hoyomax.xmasspace.spatial.NativeBridge
import com.hoyomax.xmasspace.spatial.RoomPlanes
import com.hoyomax.xmasspace.spatial.SimFrame
import com.hoyomax.xmasspace.spatial.SpatialMLHeadSource
import com.hoyomax.xmasspace.spatial.StageAudio
import com.hoyomax.xmasspace.spatial.StageLoad
import com.pico.spatial.core.container.SpatialViewContent
import com.pico.spatial.core.ecs.AccessibilityComponent
import com.pico.spatial.core.ecs.AnchorComponent
import com.pico.spatial.core.ecs.AnchorEntity
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.anchor.AnchorTarget
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.DataProvider
import com.pico.spatial.tracking.eye.EyeTrackingProvider
import com.pico.spatial.tracking.hand.HandTrackingData
import com.pico.spatial.tracking.hand.HandTrackingProvider
import com.pico.spatial.tracking.hmd.HMDTrackingProvider
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.foundation.content.SpatialView
import com.pico.spatial.ui.foundation.content.setAccessibilityActions
import com.pico.spatial.ui.foundation.gesture.TargetEntity
import com.pico.spatial.ui.foundation.gesture.detectSpatialTapGesture
import com.pico.spatial.ui.foundation.material.backgroundMaterial
import com.pico.spatial.ui.platform.LocalSpatialContainerRecenterManager
import com.pico.spatial.ui.platform.LocalStageImmersionManager
import com.pico.spatial.ui.platform.LocalStageUpperLimbRenderModelManager
import com.pico.spatial.ui.platform.Material
import com.pico.spatial.ui.platform.SpatialContainerRecenterListener
import com.pico.spatial.ui.platform.StageImmersionListener
import com.pico.spatial.ui.platform.ability.UpperLimbRenderMode
import kotlinx.coroutines.Job
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.isActive
import kotlinx.coroutines.job
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicInteger

private const val TAG = "XmasSpace"
private const val PERM_HAND = "com.picovr.permission.HAND_TRACKING"
private const val PERM_EYE = "com.picovr.permission.EYE_TRACKING"
private const val PERM_SPATIAL = "com.picovr.permission.SPATIAL_DATA"
private const val PERM_CAMERA = Manifest.permission.CAMERA
private val DEFAULT_HEAD_POS = Vector3(0f, 1.55f, 0f)
private val IDENTITY_QUAT = Quat(0f, 0f, 0f, 1f)

private object ActiveStage {
    private var owner: Job? = null
    private val lock = Mutex()

    suspend fun run(block: suspend () -> Unit) {
        val current = currentCoroutineContext().job
        owner?.cancel()
        owner = current
        try {
            lock.withLock { block() }
        } finally {
            if (owner === current) owner = null
        }
    }
}

private data class StageHudState(
    val anchored: Boolean = false,
    val heldHat: Int = -1,
    val focusedTarget: Int = -1,
    val focusedHat: Int = -1,
    val wornCount: Int = 0,
    val handMask: Int = 0,
    val eyeActive: Boolean = false,
    val demoMode: Boolean = false,
    val trackerLabel: String = "真实 MR 空间眼动瞄准",
    val trimLabel: String = "高+0cm 距100%",
    val hatStyleLabel: String = SimFrame.preferredStyleLabelZh(SimFrame.WINTER_PAIR),
    val vfxStyleLabel: String = "立体祝福",
    val blessingSummary: String = "等待送出第一顶圣诞帽",
    val blessingPhrase: String = "左手拨轮选物，双指捏住后放进右侧礼物枪",
    val doubaoReply: String = "豆包就绪 · 左手捏取装填 · 眼动瞄准 · 每人最多1顶帽",
    val immersionLevel: Int = BuildConfig.ROOM_LEVEL
)

@Composable
fun HomeStage() {
    val activity = LocalActivity.current
    val context = LocalContext.current
    val immersionManager = LocalStageImmersionManager.current
    val recenterManager = LocalSpatialContainerRecenterManager.current
    val upperLimbs = LocalStageUpperLimbRenderModelManager.current

    val immersionLevel = remember(immersionManager) {
        AtomicInteger(immersionManager.currentImmersionLevel.intValue)
    }
    DisposableEffect(immersionManager) {
        val listener = object : StageImmersionListener {
            override fun onImmersionChanged(level: Int) {
                immersionLevel.set(level)
            }
        }
        immersionManager.addImmersionListener(listener)
        immersionLevel.set(immersionManager.currentImmersionLevel.intValue)
        onDispose { immersionManager.removeImmersionListener(listener) }
    }

    val recenterFrames = remember { AtomicInteger(0) }
    DisposableEffect(recenterManager) {
        val listener = object : SpatialContainerRecenterListener {
            override fun onRecenter() {
                recenterFrames.set(4)
                Log.i(TAG, "PICO system recenter received")
            }
        }
        recenterManager.register(listener)
        onDispose { recenterManager.unregister(listener) }
    }

    val crowdTrial = remember { AtomicInteger(0) }
    val volumeTrial = remember { AtomicInteger(-1) }
    var activeHeadSource by remember { mutableStateOf<SpatialMLHeadSource?>(null) }

    // Listen for external Doubao / PICO OS 6 voice command broadcasts while Stage is active
    DisposableEffect(context) {
        val receiver = object : BroadcastReceiver() {
            override fun onReceive(ctx: Context?, intent: Intent?) {
                val cmd = intent?.getStringExtra(DoubaoCommandRouter.EXTRA_COMMAND)
                    ?: intent?.getStringExtra(DoubaoCommandRouter.EXTRA_UTTERANCE)
                val hatIdx = intent?.getIntExtra(DoubaoCommandRouter.EXTRA_HAT_INDEX, -1) ?: -1
                if (cmd == "diag_fit_a" || cmd == "diag_fit_b") {
                    activeHeadSource?.compareEars(cmd=="diag_fit_b")
                } else if (cmd == "diag_volume_on" || cmd == "diag_volume_off") {
                    volumeTrial.set(if (cmd == "diag_volume_on") 1 else 0)
                } else if (cmd == "diag_crowd_4" || cmd == "diag_crowd_5" || cmd == "diag_crowd_end" ||
                    cmd == "diag_steady_4" || cmd == "diag_steady_5") {
                    val count = cmd.last().digitToIntOrNull() ?: 0
                    crowdTrial.set(if (cmd.startsWith("diag_steady_")) -count else count)
                } else if (cmd == "diag_mask") {
                    com.hoyomax.xmasspace.spatial.SantaHatRig.probeStart = android.os.SystemClock.elapsedRealtime()
                } else if (cmd == "diag_snap") {
                    activeHeadSource?.requestDiagSnap()
                } else if (DoubaoCommandRouter.enqueueUtterance(cmd, hatIdx)) {
                    Log.i(TAG, "Doubao broadcast queued: $cmd (hat=$hatIdx)")
                }
            }
        }
        val filter = IntentFilter(DoubaoCommandRouter.ACTION_DOUBAO_COMMAND)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            context.registerReceiver(receiver, filter, Context.RECEIVER_EXPORTED)
        } else {
            @Suppress("DEPRECATION")
            context.registerReceiver(receiver, filter)
        }
        onDispose { runCatching { context.unregisterReceiver(receiver) } }
    }

    val pendingCommand = remember { AtomicInteger(SimFrame.CMD_NONE) }
    val pendingCommandArg = remember { AtomicInteger(-1) }
    val styleCycleCursor = remember { AtomicInteger(SimFrame.WINTER_PAIR) }
    val demoTargetsEnabled = remember { AtomicBoolean(false) }

    val container = remember { Entity().apply { setName("xmas_stage_container") } }
    val doubaoController = remember {
        Entity().apply {
            setName("xmas_doubao_controller")
            components.set(TransformComponent())
        }
    }
    val headProvider = remember { HMDTrackingProvider() }
    val handProvider = remember { HandTrackingProvider() }

    var viewReady by remember { mutableStateOf(false) }
    var viewContentRef by remember { mutableStateOf<SpatialViewContent?>(null) }
    var hudEntity by remember { mutableStateOf<Entity?>(null) }
    var cameraAnchorEntity by remember { mutableStateOf<Entity?>(null) }
    var activeScene by remember { mutableStateOf<XmasStageScene?>(null) }
    var hudState by remember { mutableStateOf(StageHudState()) }

    var startPanel by remember { mutableStateOf<StartPanel?>(null) }
    SpatialView(
        modifier = Modifier.fillMaxSize().pointerInput(context) {
            detectSpatialTapGesture(context, TargetEntity.any()) { tap ->
                when(tap.interactionKind) {
                    InteractionKind.GazePinch, InteractionKind.DirectPinch, InteractionKind.RayBasedPinch ->
                        startPanel?.tap(tap.targetEntity)
                    else -> Unit
                }
            }
        },
        initial = { content, attachments ->
            // Mixed stage uses the room's lighting. A fixed directional light
            // gives every wearer a bright side even when it faces the dark wall.
            container.addChild(doubaoController)
            content.addEntity(container)

            // Attach official PICO camera-target anchor so SpatialMLHeadSource reads exact camera-to-Stage pose
            val camAnchor = runCatching {
                AnchorEntity(AnchorTarget.createCameraTarget()).apply {
                    setName("xmas_camera_anchor")
                    components[AnchorComponent::class.java]?.trackingMode = AnchorComponent.TrackingMode.CONTINUOUS
                    content.addEntity(this)
                }
            }.onFailure {
                Log.w(TAG, "Camera anchor setup fallback to HMD pose: ${it.message}")
            }.getOrNull()
            cameraAnchorEntity = camAnchor

            // Publish official PICO OS 6 Spatial Accessibility actions for Doubao / AI assistant control
            doubaoController.components.set(
                AccessibilityComponent(
                    label = "圣诞礼炮豆包语音控制器",
                    value = "支持：帮我改个颜色、帽子收回、收、全部戴帽、丢雪球、切换魔法特效"
                ).apply {
                    isAccessibilityElement = true
                }
            )
            content.setAccessibilityActions(
                entity = doubaoController,
                semanticId = "xmas.doubao.controller"
            ) {
                onClick(label = "帮我改个颜色") {
                    DoubaoCommandRouter.enqueueUtterance("帮我改个颜色")
                    true
                }
                customActions = listOf(
                    CustomAccessibilityAction("帮我改个颜色") {
                        DoubaoCommandRouter.enqueueUtterance("帮我改个颜色")
                        true
                    },
                    CustomAccessibilityAction("帽子收回") {
                        DoubaoCommandRouter.enqueueUtterance("帽子收回")
                        true
                    },
                    CustomAccessibilityAction("收") {
                        DoubaoCommandRouter.enqueueUtterance("收！")
                        true
                    },
                    CustomAccessibilityAction("全部戴帽") {
                        DoubaoCommandRouter.enqueueUtterance("全部戴上")
                        true
                    },
                    CustomAccessibilityAction("丢雪球") {
                        DoubaoCommandRouter.enqueueUtterance("丢雪球")
                        true
                    },
                    CustomAccessibilityAction("切换魔法特效") {
                        DoubaoCommandRouter.enqueueUtterance("切换特效")
                        true
                    },
                    CustomAccessibilityAction("换成财神帽") {
                        DoubaoCommandRouter.enqueueUtterance("换成财神帽")
                        true
                    },
                    CustomAccessibilityAction("换成星愿帽") {
                        DoubaoCommandRouter.enqueueUtterance("换成星愿帽")
                        true
                    },
                    CustomAccessibilityAction("随机祝福帽") {
                        DoubaoCommandRouter.enqueueUtterance("随机祝福帽")
                        true
                    }
                )
            }

            val panel = attachments.entity(id = "xmas_status_hud")
            if (panel != null) {
                panel.components.set(
                    AccessibilityComponent(
                        label = "圣诞礼炮控制台",
                        value = "就绪"
                    ).apply {
                        isAccessibilityElement = true
                    }
                )
                content.setAccessibilityActions(entity = panel, semanticId = "xmas.hud.panel") {
                    customActions = listOf(
                        CustomAccessibilityAction("帽子收回") {
                            DoubaoCommandRouter.enqueueUtterance("帽子收回")
                            true
                        }
                    )
                }
            }
            hudEntity = panel
            viewContentRef = content
            viewReady = true
        },
        attachments = {
            AttachmentPanel(id = "xmas_status_hud") {
                StageStatusHud(
                    state = hudState,
                    onRecallAll = {
                        DoubaoCommandRouter.enqueueUtterance("收！")
                    },
                    onDoubaoRecolor = {
                        DoubaoCommandRouter.enqueueUtterance("帮我改个颜色")
                    },
                    onSwipeDressAll = {
                        DoubaoCommandRouter.enqueueUtterance("全部戴上")
                    },
                    onThrowSnowball = {
                        DoubaoCommandRouter.enqueueUtterance("丢雪球")
                    },
                    onCycleVfx = {
                        DoubaoCommandRouter.enqueueUtterance("切换特效")
                    },
                    onCycleHatStyle = {
                        val next = styleCycleCursor.updateAndGet(SimFrame::nextTray)
                        pendingCommandArg.set(next)
                        pendingCommand.set(SimFrame.CMD_SET_STYLE)
                    },
                    onToggleDemo = {
                        demoTargetsEnabled.set(!demoTargetsEnabled.get())
                    },
                    onRecenter = { pendingCommand.set(SimFrame.CMD_RECENTER) },
                    onTrimDown = { activeHeadSource?.adjustLift(-0.02f) },
                    onTrimUp = { activeHeadSource?.adjustLift(+0.02f) },
                    onTrimCloser = { activeHeadSource?.adjustDepthScale(-0.06f) },
                    onTrimFarther = { activeHeadSource?.adjustDepthScale(+0.06f) }
                )
            }
        }
    )

    LaunchedEffect(activity, viewReady) {
        if (!viewReady || activity == null) return@LaunchedEffect
        ActiveStage.run {
            val loader = StageLoad(activity, this)
            val stageRoot = Entity().apply {
                setName("xmas_stage_root")
                components.set(TransformComponent())
                enabled = false
            }
            container.addChild(stageRoot)
            var createdScene: XmasStageScene? = null
            val audio = StageAudio(activity,stageRoot,loader)

            try {
                loader.awaitDisplay()
                upperLimbs.setUpperLimbRenderMode(UpperLimbRenderMode.Visible)
                Log.i(TAG, "HMD tracking start="+headProvider.start())
                val uiLoad=StageLoad(activity, this)
                val panel=StartPanel(activity,container,uiLoad)
                startPanel=panel
                uiLoad.finish()
                fun positionLobby(){
                    val pose=headProvider.latestData?.hmdPose ?:return
                    panel.place(container.convertPositionFrom(pose.position,null),
                        container.convertRotationFrom(pose.rotation,null))
                }
                panel.progress(0f)
                positionLobby()
                withFrameNanos { }
                val scene = loader.measure {
                    loader.awaitDisplay()
                    val s = XmasStageScene.create(activity, stageRoot, loader)
                    createdScene = s
                    s.attachDeckAudio(audio)
                    loader.finish { fraction ->
                        positionLobby()
                        panel.progress(fraction*.98f)
                    }
                    panel.progress(1f)
                    withFrameNanos { }
                    s
                }
                scene.attachHud(hudEntity)
                viewContentRef?.let { scene.bindSpatialAccessibility(it) }
                activeScene = scene
                stageRoot.enabled = true

                val nativeVer = NativeBridge.version()
                NativeBridge.reset()
                Log.i(TAG, "XmasSpace Stage ready nativeVer=$nativeVer stageStyle=${BuildConfig.STAGE_STYLE}")

                val limbs=if(scene.hasPreviews)UpperLimbRenderMode.Hidden else UpperLimbRenderMode.Visible
                upperLimbs.setUpperLimbRenderMode(limbs)
                val roomPlanes = RoomPlanes()
                val headTracker = HeadTracker()
                val eyeProvider = EyeTrackingProvider()
                val handFrames = HandFrames<HandTrackingData>()
                val stageHands = StageHands()
                val costs = PlayCosts()
                val freshness = Array(2) { HandFreshness() }

                val input = SimFrame.createInputBuffer(crowd = true)
                var trialStart = 0L
                var trialLast = 0L
                var trialFrames = 0
                var trialPhase = -1
                var trialWorn = 0
                var trialTime = 0L
                var effectTime = 0L
                var tracked = 0
                var ageSum = 0L
                val output = SimFrame.createOutputBuffer()

                var handTracking = false
                var permissionsRequested = false
                var eyeStarted = false
                var headSource: SpatialMLHeadSource? = null
                var nextEyeCheck = 0L
                var floorStarted = false
                var stageFloorApplied = false
                var seeded = false
                var poseFrames = 0
                var waitFrames = 0
                var lastFrameNanos = 0L
                var lastHudUpdateNanos = 0L
                var lastHandActive = false
                var latestDoubaoReply = "豆包就绪：注视帽子说「帮我改个颜色」或「收！」"

                var inBackground = false
                val lifecycleOwner = activity as? LifecycleOwner
                val lifecycleObserver = object : DefaultLifecycleObserver {
                    override fun onPause(owner: LifecycleOwner) {
                        inBackground = true
                        scene.previewHands(null,null)
                        scene.interruptHold()
                        panel.cancel()
                        handFrames.suspendInput()
                        audio.setActive(false)
                        headSource?.onPause()
                        lastFrameNanos = 0L
                    }

                    override fun onResume(owner: LifecycleOwner) {
                        upperLimbs.setUpperLimbRenderMode(limbs)
                        inBackground = false
                        audio.setActive(true)
                        headSource?.onResume()
                    }
                }

                val handListener = object : DataProvider.DataListener<HandTrackingData> {
                    override fun onProvideData(data: HandTrackingData) {
                        handFrames.offer(data, System.nanoTime())
                    }
                }

                try {
                    lifecycleOwner?.lifecycle?.addObserver(lifecycleObserver)
                    handProvider.addListener(handListener)

                    while (isActive) {
                        withFrameNanos { frameNanos ->
                            if (!isActive || frameNanos == lastFrameNanos) return@withFrameNanos
                            if (!loader.interactive || inBackground) {
                                panel.cancel()
                                scene.interruptHold()
                                handFrames.suspendInput()
                                lastFrameNanos = 0L
                                return@withFrameNanos
                            }

                            val nowNanos = System.nanoTime()
                            val dt = if (lastFrameNanos == 0L) 0f else (frameNanos - lastFrameNanos) * 1e-9f
                            lastFrameNanos = frameNanos

                            // 1. HMD pose + stage floor fallback (zero per-frame fallback allocations!)
                            var headPos = DEFAULT_HEAD_POS
                            var headRot = IDENTITY_QUAT
                            val trackedHead = headProvider.latestData?.hmdPose
                            if (trackedHead != null && headProvider.state == DataProvider.State.STARTED) {
                                headPos = stageRoot.convertPositionFrom(trackedHead.position, null)
                                headRot = stageRoot.convertRotationFrom(trackedHead.rotation, null)
                                val fx = SimFrame.forwardX(headRot)
                                val fy = SimFrame.forwardY(headRot)
                                val fz = SimFrame.forwardZ(headRot)

                                input[SimFrame.IN_HEAD_X] = headPos.x
                                input[SimFrame.IN_HEAD_Y] = headPos.y
                                input[SimFrame.IN_HEAD_Z] = headPos.z
                                input[SimFrame.IN_FWD_X] = fx
                                input[SimFrame.IN_FWD_Z] = fz

                                if (!stageFloorApplied || recenterFrames.get() == 1) {
                                    val stageFloor = stageRoot.convertPositionFrom(Vector3.ZERO, null).y
                                    if (stageFloor.isFinite() && (headPos.y - stageFloor) in 0.60f..2.55f) {
                                        NativeBridge.setFloor(stageFloor)
                                        stageFloorApplied = true
                                    }
                                }

                                if (recenterFrames.get() > 0 && (fx * fx + fz * fz) > 0.015f) {
                                    if (recenterFrames.decrementAndGet() == 0) {
                                        NativeBridge.recenter(headPos.x, headPos.y, headPos.z, fx, fz)
                                        headTracker.recenter(headPos, Vector3(fx, 0f, fz))
                                    }
                                }

                                if (!seeded && ++poseFrames >= 8) {
                                    NativeBridge.seed(headPos.x, headPos.y, headPos.z, fx, fy, fz)
                                    headTracker.recenter(headPos, Vector3(fx, 0f, fz))
                                    seeded = true
                                }
                            } else if (!seeded && ++waitFrames >= 120) {
                                NativeBridge.seed(0f, 1.55f, 0f, 0f, 0f, -1f)
                                headTracker.recenter(headPos, Vector3(0f, 0f, -1f))
                                seeded = true
                            }

                            // 2. Deferred Hand + Eye + Spatial runtime permission check (throttled to 1 Hz — zero per-frame Android Binder IPC!)
                            if (frameNanos >= nextEyeCheck) {
                                nextEyeCheck = frameNanos + 1_000_000_000L
                                val handPermitted = activity.checkSelfPermission(PERM_HAND) == PackageManager.PERMISSION_GRANTED
                                if (!handPermitted && handTracking) {
                                    handTracking = false
                                    runCatching { handProvider.stop() }
                                } else if (!handTracking && handPermitted) {
                                    handTracking = true
                                    runCatching { handProvider.start() }
                                        .onSuccess { Log.i(TAG, "Hand tracking started: $it") }
                                        .onFailure { Log.w(TAG, "Hand tracking failed", it) }
                                } else if (!permissionsRequested && seeded &&
                                    !activity.isFinishing && !activity.isDestroyed
                                ) {
                                    val missing = ArrayList<String>(4)
                                    if (!handPermitted) missing.add(PERM_HAND)
                                    if (activity.checkSelfPermission(PERM_EYE) != PackageManager.PERMISSION_GRANTED) {
                                        missing.add(PERM_EYE)
                                    }
                                    if (activity.checkSelfPermission(PERM_CAMERA) != PackageManager.PERMISSION_GRANTED) {
                                        missing.add(PERM_CAMERA)
                                    }
                                    if (activity.checkSelfPermission(PERM_SPATIAL) != PackageManager.PERMISSION_GRANTED) {
                                        missing.add(PERM_SPATIAL)
                                    }
                                    if (missing.isNotEmpty()) {
                                        permissionsRequested = true
                                        activity.requestPermissions(missing.toTypedArray(), 412)
                                    }
                                }
                                if (headSource == null && activity.checkSelfPermission(PERM_CAMERA) == PackageManager.PERMISSION_GRANTED) {
                                    val src = SpatialMLHeadSource(activity)
                                    src.start()
                                    headSource = src
                                    activeHeadSource = src
                                    headTracker.attachLiveSource(src)
                                    Log.i(TAG, "Attached live PICO SpatialML stereo+depth multi-face head tracker")
                                } else if (headSource != null && !inBackground) {
                                    headSource?.onResume()
                                }
                                if (!eyeStarted && activity.checkSelfPermission(PERM_EYE) == PackageManager.PERMISSION_GRANTED) {
                                    eyeStarted = true
                                    runCatching { eyeProvider.start() }
                                }
                                if (!floorStarted && activity.checkSelfPermission(PERM_SPATIAL) == PackageManager.PERMISSION_GRANTED) {
                                    floorStarted = true
                                    roomPlanes.start(stageRoot) { floorY -> NativeBridge.setFloor(floorY) }
                                }
                            }

                            val handActive = handTracking && handProvider.state == DataProvider.State.STARTED
                            handFrames.drain(nowNanos, handActive)
                            if (handFrames.interrupted) {
                                freshness[0].reset()
                                freshness[1].reset()
                            }
                            if (handFrames.needsRestart(
                                    nowNanos,
                                    handTracking && (handActive || handProvider.state == DataProvider.State.STOPPED)
                                )
                            ) {
                                runCatching {
                                    handProvider.stop()
                                    handProvider.start()
                                }
                            }

                            val handRead=System.nanoTime()
                            val handData = handFrames.newest
                            val reused=stageHands.restore(input,handData!=null && handFrames.count==0 &&
                                !handFrames.interrupted && !handFrames.stale && recenterFrames.get()==0 &&
                                pendingCommand.get()!=SimFrame.CMD_RECENTER && dt>0f)
                            if(!reused) {
                                SimFrame.writeHand(handData?.left, stageRoot, input, SimFrame.IN_LEFT_HAND)
                                SimFrame.writeHand(handData?.right, stageRoot, input, SimFrame.IN_RIGHT_HAND)
                                if(handData!=null)stageHands.save(input)
                            }
                            freshness[0].filter(input, SimFrame.IN_LEFT_HAND, nowNanos)
                            freshness[1].filter(input, SimFrame.IN_RIGHT_HAND, nowNanos)
                            val handDone=System.nanoTime()
                            if(BuildConfig.HAND_PREVIEW)scene.previewHands(handData,input)

                            // 3. Eye gaze tracking (falls back automatically to HMD forward ray)
                            val eyePose = if (eyeStarted && eyeProvider.state == DataProvider.State.STARTED) {
                                eyeProvider.latestData?.eyePose
                            } else {
                                null
                            }
                            if (eyePose != null) {
                                val gOrigin = stageRoot.convertPositionFrom(eyePose.position, null)
                                val gRot = stageRoot.convertRotationFrom(eyePose.rotation, null)
                                SimFrame.writeGaze(gOrigin, gRot, input)
                            } else {
                                SimFrame.writeGaze(headPos, headRot, input)
                            }

                            // 4. Keep room geometry current. The launcher queries it on the barrel axis.
                            if (floorStarted) roomPlanes.update()
                            input[SimFrame.IN_GAZE_HIT_DIST] = Float.NaN

                            // 5. Head perception targets (live SpatialML 6-DoF world-locked tracker or solo Demo targets)
                            val activeMl = headSource
                            if (activeMl != null) {
                                activeMl.updateGazeRay(
                                    Vector3(input[SimFrame.IN_GAZE_OX], input[SimFrame.IN_GAZE_OY], input[SimFrame.IN_GAZE_OZ]),
                                    Vector3(input[SimFrame.IN_GAZE_DX], input[SimFrame.IN_GAZE_DY], input[SimFrame.IN_GAZE_DZ]),
                                    input[SimFrame.IN_GAZE_VALID] > 0.5f
                                )
                                val camEnt = cameraAnchorEntity
                                if (camEnt != null) {
                                    val camP = stageRoot.convertPositionFrom(Vector3.ZERO, camEnt)
                                    val camR = stageRoot.convertRotationFrom(IDENTITY_QUAT, camEnt)
                                    val dx = camP.x - headPos.x
                                    val dy = camP.y - headPos.y
                                    val dz = camP.z - headPos.z
                                    val dSq = dx * dx + dy * dy + dz * dz
                                    activeMl.updateCameraAnchorPose(camP, camR, dSq in 1e-6f..0.0625f)
                                }
                            }
                            if (trialStart != 0L && nowNanos-trialStart > 65_000_000_000L) crowdTrial.set(0)
                            val toggle = volumeTrial.getAndSet(-1)
                            if (toggle >= 0) {
                                scene.effectsEnabled = toggle == 1
                                Log.i(TAG, "Volume04 enabled=${scene.effectsEnabled}")
                            }
                            val trialRequest = crowdTrial.get()
                            if (trialRequest != 0) scene.skipOpeningForTrial()
                            val count = kotlin.math.abs(trialRequest)
                            val changed = count != headTracker.crowdCount
                            if (changed) {
                                headTracker.crowdCount = count
                                trialStart = if (count == 0) 0L else nowNanos
                                trialLast = nowNanos
                                trialFrames = 0
                                trialPhase = -1
                                trialWorn = 0
                                trialTime = 0L
                                if (count > 0) headTracker.recenter(headPos, Vector3(SimFrame.forwardX(headRot),0f,SimFrame.forwardZ(headRot)))
                                tracked = 0
                                ageSum = 0L
                                effectTime = 0L
                                Log.i(TAG,"CrowdTrial begin count=$count")
                            }
                            val showDemo = demoTargetsEnabled.get() && count == 0
                            headTracker.demoEnabled = showDemo
                            headTracker.update(nowNanos, headPos, headRot,output)
                            SimFrame.clearTargets(input)
                            for (tIdx in 0 until SimFrame.MAX_TARGETS) {
                                SimFrame.writeTarget(tIdx, headTracker.targets[tIdx], input)
                            }

                            // 6. Consume queued Doubao voice / Accessibility actions
                            var cmd = when {
                                !scene.openingActive -> pendingCommand.getAndSet(SimFrame.CMD_NONE)
                                pendingCommand.compareAndSet(SimFrame.CMD_RECENTER,SimFrame.CMD_NONE) -> SimFrame.CMD_RECENTER
                                else -> SimFrame.CMD_NONE
                            }
                            var cmdArg = if (scene.openingActive) -1 else pendingCommandArg.getAndSet(-1)
                            if (!scene.openingActive && cmd == SimFrame.CMD_NONE) {
                                val dispatch = DoubaoCommandRouter.poll()
                                if (dispatch != null) {
                                    latestDoubaoReply = dispatch.replyZh
                                    when (val a = dispatch.action) {
                                        is DoubaoAction.RecolorGazedHat -> {
                                            cmd = SimFrame.CMD_RECOLOR_HAT
                                            cmdArg = a.hatIndex
                                        }
                                        DoubaoAction.RecallAllHats -> {
                                            cmd = SimFrame.CMD_RECALL_ALL
                                            cmdArg = -1
                                        }
                                        DoubaoAction.DressAllInView -> {
                                            cmd = SimFrame.CMD_SWIPE_DRESS_ALL
                                            cmdArg = -1
                                        }
                                        is DoubaoAction.ThrowSnowball -> {
                                            cmd = SimFrame.CMD_THROW_SNOWBALL
                                            cmdArg = a.targetIndex
                                        }
                                        is DoubaoAction.SwitchVfxStyle -> {
                                            if (a.styleIndex < 0) scene.cycleVfxStyle() else scene.setVfxStyle(a.styleIndex)
                                            latestDoubaoReply = "豆包：特效已切换为「${scene.vfxStyleLabelZh()}」✨"
                                        }
                                        is DoubaoAction.SetHatStyle -> {
                                            cmd = SimFrame.CMD_SET_STYLE
                                            cmdArg = a.styleArg
                                            styleCycleCursor.set(if (a.styleArg in 100 until 100 + SimFrame.STYLE_COUNT) a.styleArg - 100 else a.styleArg)
                                        }
                                    }
                                }
                            }

                            // 7. Step ARM64 C++17 480 Hz hat + wand-swipe + AirHoops snowball physics
                            val immersion = immersionLevel.get()
                            if (cmd == SimFrame.CMD_RECENTER) {
                                headTracker.recenter(headPos, Vector3(SimFrame.forwardX(headRot), 0f, SimFrame.forwardZ(headRot)))
                            }
                            // Automated diagnostics keep the live detector running and replace only the
                            // poses sent to the simulator. Each cycle exercises launch, impact and follow.
                            if (changed) cmd = SimFrame.CMD_RECALL_ALL
                            if (count > 0) {
                                val phase = ((nowNanos-trialStart)/1_000_000L % 6000L).toInt()
                                if (phase < trialPhase) cmd = SimFrame.CMD_RECALL_ALL
                                if (phase >= 170 && trialPhase < 170 &&
                                    (trialRequest > 0 || nowNanos-trialStart < 6_000_000_000L)) {
                                    cmd = SimFrame.CMD_SET_STYLE
                                    cmdArg = SimFrame.WINTER_SINGLE + (((nowNanos-trialStart)/6_000_000_000L).toInt()%3)*4
                                }
                                if ((phase >= 600 && trialPhase < 600) ||
                                    (phase >= 2400 && trialPhase < 2400)) cmd = SimFrame.CMD_SWIPE_DRESS_ALL
                                trialPhase = phase
                            }
                            input[SimFrame.IN_COMMAND] = cmd.toFloat()
                            input[SimFrame.IN_COMMAND_ARG] = cmdArg.toFloat()
                            input[SimFrame.IN_IMMERSION] = immersion.toFloat()
                            input[SimFrame.IN_INTERRUPTED] = if (handFrames.interrupted || (lastHandActive && !handActive)) 1f else 0f
                            input[SimFrame.IN_FLOOR_Y] = Float.NaN
                            lastHandActive = handActive

                            if (dt>.10f || dt<=0f) scene.interruptHold()
                            if (!scene.hasStarted && trackedHead!=null) {
                                val eyeOrigin=eyePose?.let { stageRoot.convertPositionFrom(it.position,null) } ?: headPos
                                val eyeRay=eyePose?.let { stageRoot.convertRotationFrom(it.rotation,null) } ?: headRot
                                if (panel.frame(headPos,headRot,stageRoot.convertPositionTo(eyeOrigin,null),
                                        stageRoot.convertRotationTo(eyeRay,null),output[SimFrame.OUT_CALIBRATED]>.5f,
                                        cmd==SimFrame.CMD_RECENTER)) scene.startGame()
                            }
                            val deckStart=System.nanoTime()
                            audio.listen(headPos,headRot,dt)
                            scene.sampleHand(input, output, dt, if (floorStarted) roomPlanes else null)
                            val deckDone=System.nanoTime()
                            if (scene.hasStarted) panel.hide()
                            // Only native free throws use a room intersection along the gaze ray.
                            if (floorStarted && input[SimFrame.IN_GAZE_VALID] > .5f &&
                                (cmd == SimFrame.CMD_THROW_HAT || cmd == SimFrame.CMD_THROW_SNOWBALL ||
                                 input[SimFrame.IN_LEFT_HAND] > .5f || input[SimFrame.IN_RIGHT_HAND] > .5f)) {
                                input[SimFrame.IN_GAZE_HIT_DIST] = roomPlanes.raycast(
                                    input[SimFrame.IN_GAZE_OX], input[SimFrame.IN_GAZE_OY], input[SimFrame.IN_GAZE_OZ],
                                    input[SimFrame.IN_GAZE_DX], input[SimFrame.IN_GAZE_DY], input[SimFrame.IN_GAZE_DZ])
                            }
                            NativeBridge.tick(dt, input, output)
                            scene.publishDeck(output)
                            // Report live wand-swipe gesture feedback cleanly
                            val evt = output[SimFrame.OUT_EVENT].toInt()
                            if (evt == SimFrame.EVT_SWIPE_ALL) {
                                latestDoubaoReply = "已向还没戴帽的人送出祝福帽 🎅"
                            } else if (evt == SimFrame.EVT_LANDED) {
                                val hi = output[SimFrame.OUT_EVENT_HAT].toInt()
                                if (hi in 0 until SimFrame.HAT_COUNT) {
                                    val st = SimFrame.hatStyle(output, hi)
                                    val sName = SimFrame.wearableName(output, hi)
                                    val blessing = SimFrame.STYLE_BLESSINGS_ZH.getOrElse(st) { "福运当头" }
                                    latestDoubaoReply = "✨ $sName 已戴上：粒子祝福「$blessing」飘出！"
                                }
                            } else if (evt == SimFrame.EVT_RECOLORED) {
                                val hi = output[SimFrame.OUT_EVENT_HAT].toInt()
                                if (hi in 0 until SimFrame.HAT_COUNT) {
                                    val cName = SimFrame.COLOR_NAMES_ZH.getOrElse(SimFrame.hatColor(output, hi)) { "随机色" }
                                    latestDoubaoReply = "豆包：圣诞帽 #${hi + 1} 已变为「$cName」✨"
                                }
                            }

                            // 8. Apply the registered hats, live props and spatial effects.
                            val renderStart=System.nanoTime()
                            scene.applyFrame(output, headTracker.targets, showDemo, headPos, headRot)
                            val renderDone=System.nanoTime()
                            audio.refresh()
                            if(scene.hasStarted && count==0) {
                                costs.frame(nowNanos,dt,handRead,handDone,deckStart,deckDone,
                                    renderStart,renderDone,System.nanoTime(),scene.volumeNanos,
                                    scene.wheelMoving,scene.hiddenKeys,reused,
                                    output[SimFrame.OUT_WORN_COUNT].toInt(),headTracker.realSampleAge)
                                    ?.let { Log.i(TAG,it) }
                            }
                            if (count > 0) {
                                trialFrames++
                                trialTime += System.nanoTime() - nowNanos
                                effectTime += scene.volumeNanos
                                if (headTracker.realSampleAge in 0..220) {
                                    tracked++
                                    ageSum += headTracker.realSampleAge
                                }
                                if (output[SimFrame.OUT_WORN_COUNT].toInt() == count) trialWorn++
                                if (nowNanos - trialLast >= 1_000_000_000L) {
                                    Log.i(TAG, "CrowdTrial n=$count frames=$trialFrames full=$trialWorn dtMs=${(nowNanos-trialLast)/1_000_000} updateUs=${trialTime/trialFrames/1000} enabled=${scene.effectsEnabled} fxUs=${effectTime/trialFrames/1000} tracked=$tracked ageMs=${ageSum/maxOf(1,tracked)} vision=${activeMl?.visionFrames}")
                                    effectTime = 0L
                                    tracked = 0
                                    ageSum = 0L
                                    trialLast = nowNanos
                                    trialFrames = 0
                                    trialWorn = 0
                                    trialTime = 0L
                                }
                            }

                            // 9. Throttle SpatialUI HUD recomposition (~5 Hz)
                            if (frameNanos - lastHudUpdateNanos >= 200_000_000L) {
                                lastHudUpdateNanos = frameNanos
                                val nextHud = StageHudState(
                                    anchored = output[SimFrame.OUT_CALIBRATED] > 0.5f,
                                    heldHat = output[SimFrame.OUT_HELD_HAT].toInt(),
                                    focusedTarget = output[SimFrame.OUT_FOCUSED_TARGET].toInt(),
                                    focusedHat = output[SimFrame.OUT_FOCUSED_HAT].toInt(),
                                    wornCount = output[SimFrame.OUT_WORN_COUNT].toInt(),
                                    handMask = output[SimFrame.OUT_HAND_MASK].toInt(),
                                    eyeActive = eyePose != null,
                                    demoMode = showDemo,
                                    trackerLabel = headTracker.modeLabel,
                                    trimLabel = headSource?.trimSummaryZh ?: "高+0cm 距100%",
                                    hatStyleLabel = SimFrame.preferredStyleLabelZh(SimFrame.preferredStyle(output)),
                                    vfxStyleLabel = scene.vfxStyleLabelZh(),
                                    blessingSummary = scene.blessingStats.compactSummaryZh,
                                    blessingPhrase = scene.blessingStats.lastBlessingPhraseZh,
                                    doubaoReply = latestDoubaoReply,
                                    immersionLevel = immersion
                                )
                                if (nextHud != hudState) hudState = nextHud
                            }
                        }
                    }
                } finally {
                    lifecycleOwner?.lifecycle?.removeObserver(lifecycleObserver)
                    roomPlanes.stop()
                    headTracker.close()
                    activeHeadSource = null
                    if (handTracking) runCatching { handProvider.stop() }
                    handProvider.removeListener(handListener)
                    if (eyeStarted) runCatching { eyeProvider.stop() }
                }
            } finally {
                if(BuildConfig.HAND_PREVIEW)runCatching { upperLimbs.setUpperLimbRenderMode(UpperLimbRenderMode.Visible) }
                runCatching { headProvider.stop() }
                startPanel?.close()
                startPanel=null
                activeScene = null
                stageRoot.enabled = false
                audio.close()
                createdScene?.close()
                stageRoot.removeFromParent()
            }
        }
    }
}

@Composable
private fun StageStatusHud(
    state: StageHudState,
    onRecallAll: () -> Unit,
    onDoubaoRecolor: () -> Unit,
    onSwipeDressAll: () -> Unit,
    onThrowSnowball: () -> Unit,
    onCycleVfx: () -> Unit,
    onCycleHatStyle: () -> Unit,
    onToggleDemo: () -> Unit,
    onRecenter: () -> Unit,
    onTrimDown: () -> Unit,
    onTrimUp: () -> Unit,
    onTrimCloser: () -> Unit,
    onTrimFarther: () -> Unit
) {
    val handText = when (state.handMask) {
        0 -> "等待手部进入视野"
        1 -> "左手追踪中"
        2 -> "右手追踪中"
        else -> "双手追踪中"
    }
    val holdText = if (state.heldHat >= 0) "捏持中 #${state.heldHat + 1}（转腕查看，松开回架或锁盖）" else "空中漂浮待取"
    val gazeHatText = if (state.focusedHat >= 0) "注视圣诞帽 #${state.focusedHat + 1}" else "未注视帽子"
    val gazeTargetText = if (state.focusedTarget >= 0) "锁定人物 #${state.focusedTarget + 1}" else "注视人物头部"

    Column(
        modifier = Modifier
            .width(620.dp)
            .clip(RoundedCornerShape(24.dp))
            .backgroundMaterial(true, Material.Regular)
            .padding(24.dp),
        horizontalAlignment = Alignment.Start,
        verticalArrangement = Arrangement.spacedBy(9.dp)
    ) {
        Text(
            text = stringResource(R.string.stage_title),
            color = PicoTheme.colorScheme.labelPrimary,
            style = PicoTheme.typography.titleLarge
        )
        Text(
            text = "左手横拨选物 · 两指捏取 · 入舱后松开 · 按红钮发射",
            color = PicoTheme.colorScheme.labelSecondary,
            style = PicoTheme.typography.bodyMedium
        )
        Spacer(modifier = Modifier.height(2.dp))
        Text(
            text = "款式: ${state.hatStyleLabel} · $holdText · 已戴上 ${state.wornCount}/${SimFrame.MAX_TARGETS}",
            color = PicoTheme.colorScheme.labelPrimary,
            style = PicoTheme.typography.bodyLarge
        )
        Text(
            text = "祝福统计: ${state.blessingSummary} · 「${state.blessingPhrase}」",
            color = PicoTheme.colorScheme.labelPrimary,
            style = PicoTheme.typography.bodyMedium
        )
        Text(
            text = "眼动: $gazeTargetText · $gazeHatText（${if (state.eyeActive) "眼动" else "头显视线"}）",
            color = PicoTheme.colorScheme.labelSecondary,
            style = PicoTheme.typography.bodyMedium
        )
        Text(
            text = "手部: $handText · 追踪源: ${state.trackerLabel}",
            color = PicoTheme.colorScheme.labelSecondary,
            style = PicoTheme.typography.bodyMedium
        )
        Text(
            text = state.doubaoReply,
            color = PicoTheme.colorScheme.labelPrimary,
            style = PicoTheme.typography.bodyMedium
        )
        Spacer(modifier = Modifier.height(4.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Button(onClick = onDoubaoRecolor) {
                Text(
                    text = "豆包:改个颜色",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
            Button(onClick = onRecallAll) {
                Text(
                    text = "豆包:收!",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
            Button(onClick = onSwipeDressAll) {
                Text(
                    text = "全员随机戴帽",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
            Button(onClick = onCycleHatStyle) {
                Text(
                    text = "换帽:${state.hatStyleLabel}",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Button(onClick = onThrowSnowball) {
                Text(
                    text = "丢雪球",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
            Button(onClick = onCycleVfx) {
                Text(
                    text = "特效:${state.vfxStyleLabel}",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
            Button(onClick = onToggleDemo) {
                Text(
                    text = if (state.demoMode) "关闭演练" else "开启演练",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
            Button(onClick = onRecenter) {
                Text(
                    text = stringResource(R.string.btn_recenter),
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Button(onClick = onTrimDown) {
                Text(
                    text = "套低-2cm",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
            Button(onClick = onTrimUp) {
                Text(
                    text = "抬高+2cm",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
            Button(onClick = onTrimCloser) {
                Text(
                    text = "拉近",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
            Button(onClick = onTrimFarther) {
                Text(
                    text = "推远(${state.trimLabel})",
                    color = PicoTheme.colorScheme.labelPrimary,
                    style = PicoTheme.typography.labelLarge
                )
            }
        }
    }
}
