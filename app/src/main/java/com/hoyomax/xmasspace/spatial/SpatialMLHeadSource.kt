package com.hoyomax.xmasspace.spatial

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.util.Log
import java.io.File
import java.io.FileOutputStream
import com.google.android.gms.tasks.Tasks
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.face.Face
import com.google.mlkit.vision.face.FaceDetection
import com.google.mlkit.vision.face.FaceDetector
import com.google.mlkit.vision.face.FaceDetectorOptions
import com.google.mlkit.vision.face.FaceLandmark
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.ml.readback.readbackContentSuspend
import com.pico.spatial.ml.securemr.Pipeline
import com.pico.spatial.ml.securemr.SpatialMLInstance
import com.pico.spatial.ml.securemr.SpatialMLSession
import com.pico.spatial.ml.securemr.Tensor
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import java.nio.ByteOrder
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.acos
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin
import kotlin.math.sqrt

/** Register rectified camera observations at exposure time and publish short-horizon Stage poses. */
internal class SpatialMLHeadSource(private val context: Context) : HeadPerceptionSource {

    private val appContext = context.applicationContext
    // This branch is independent of ML Kit face landmarks. A confirmed box can
    // survive a turn and can ALSO bootstrap a wearer who never showed a face.
    private val crowns=CrownDetector(appContext.assets)
    private var lastBoxes:CrownDetector.Result?=null
    private class Candidate(val pos:Vector3,val time:Long,val hits:Int,val depth:Float,val yaw:Float)
    private var history=emptyList<Candidate>()
    private var measurements=emptyList<Candidate>()
    @Volatile var silhouettes:List<TrackedHead> = emptyList()
        private set
    private suspend fun updateCrowns(t:Long,pose:InterpolatedPose,fx:Float,fy:Float,cx:Float,cy:Float,
                                     probe:StereoRange?,task:Pipeline.RunTask) {
        val pending=crowns.take()
        if(pending!=null){
            lastBoxes=pending
            history=measurements
            measurements=emptyList()
        }
        val list=lastBoxes ?: return
        if(list.boxes.isEmpty() || t-list.time !in 0L..790_000_000L){
            if(silhouettes.isNotEmpty())silhouettes=emptyList()
            return
        }
        val exposure=if(pending==null)pose else lookupInterpolatedPose(list.time) ?: return
        val heads=ArrayList<TrackedHead>()
        val measured=ArrayList<Candidate>()
        var stereoUsed=false
        for((i,b) in list.boxes.withIndex()){
            // Only probe live stereo at a matched point of the CURRENT exposure.
            val matched=b.patch.match(argbPixels,t,true)
            if(!matched && pending==null) {
                val old=measurements.getOrNull(i) ?: continue
                measured.add(old)
                if(old.hits>=2)heads.add(backView(i,old,b.score))
                continue
            }
            val frame=if(matched)pose else exposure
            val u=if(matched)b.patch.u else b.x
            val v=if(matched)b.patch.v else b.y
            val stamp=if(matched)t else list.time
            val d=(CrownDetector.range(b.w,b.h,fx,fy)*trimDepthScale).coerceIn(.39f,5.45f)
            val px=if(frame.hasCamAnchor)0f else FALLBACK_LEFT_CAM_X_M
            val py=if(frame.hasCamAnchor)0f else FALLBACK_LEFT_CAM_Y_M
            fun world(z:Float):Vector3 {
                val a=rotateVec(frame.camRot,Vector3((u-cx)*z/fx+px,(cy-v)*z/fy+py,-z))
                return Vector3(frame.camPos.x+a.x,frame.camPos.y+a.y+.0735f,frame.camPos.z+a.z)
            }
            val rough=world(d)
            fun diff(p:Candidate):Float{
                val x=rough.x-p.pos.x;val y=rough.y-p.pos.y;val z=rough.z-p.pos.z
                return x*x+2*y*y+z*z
            }
            val prior=if(pending==null)measurements.getOrNull(i) else
                history.minByOrNull{diff(it)}?.takeIf {stamp-it.time in 0L..1_050_000_000L &&
                    diff(it)<(.32f+d*.16f)*(.32f+d*.16f)}
            var range=d
            if(probe!=null && matched && pending!=null && !stereoUsed){
                stereoUsed=true
                val metric=runCatching { probe.measure(u,v,b.w*.55f,task)*trimDepthScale }.getOrDefault(0f)
                if(metric in d*.69f..d*1.24f) range=.83f*(metric+.082f)+.17f*d
            }
            if(prior!=null){
                val step=range-prior.depth
                range=if(pending==null)prior.depth else prior.depth+step.coerceIn(-.32f,.32f)*
                    (if(abs(step)<.066f).18f else .65f)
            }
            val observed=(prior?.hits ?: 0)+(if(pending!=null)1 else 0)
            val hits=CrownDetector.support(observed,b.score,matched,t-list.time)
            val pos=world(range)
            val obs=Candidate(pos,stamp,hits,range,kotlin.math.atan2(pos.x-frame.camPos.x,pos.z-frame.camPos.z))
            measured.add(obs)
            if(hits>=2)heads.add(backView(i,obs,b.score))
        }
        measurements=measured
        silhouettes=heads
    }
    private fun backView(i:Int,obs:Candidate,score:Float):TrackedHead {
        val p=obs.pos
        val yaw=obs.yaw
        return TrackedHead(i,true,true,p,Quat(0f,sin(yaw*.5f),0f,cos(yaw*.5f)),
            1f,score,obs.time,0,outline=true)
    }

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    @Volatile private var activeMode: String = "SpatialML 初始化中"
    @Volatile private var activeFaceCount = 0
    @Volatile private var framesProcessed = 0
    val visionFrames get() = framesProcessed
    @Volatile private var usingFallback = false
    @Volatile private var paused = false
    @Volatile private var closed = false
    @Volatile private var workerJob: Job? = null

    private var fallbackSource: VstCameraHeadSource? = null

    // Live runtime micro-trim offsets (adjustable from HUD for millimeter headset fit)
    @Volatile var trimLiftM: Float = DEFAULT_FOREHEAD_OFFSET_M
    @Volatile var trimDepthScale: Float = 1.00f

    // Live Stage-space eye-gaze ray for crowd target prioritization
    @Volatile private var gazeOrigin = Vector3(0f, 1.55f, 0f)
    @Volatile private var gazeDir = Vector3(0f, 0f, -1f)
    @Volatile private var gazeValid = false

    fun updateGazeRay(origin: Vector3, dir: Vector3, valid: Boolean) {
        gazeOrigin = origin
        gazeDir = dir
        gazeValid = valid
    }

    override val label: String
        get() = when {
            usingFallback -> fallbackSource?.label ?: "VST 相机追踪中"
            activeFaceCount > 0 -> "SpatialML 6DoF锁头($activeFaceCount 人)"
            framesProcessed > 0 -> "SpatialML 已就绪(直视人群)"
            else -> activeMode
        }

    val trimSummaryZh: String
        get() = if (usingFallback) {
            fallbackSource?.trimSummaryZh ?: "高+0cm 距100%"
        } else {
            "高${"%+.0f".format((trimLiftM - DEFAULT_FOREHEAD_OFFSET_M) * 100f)}cm 距${"%.0f".format(trimDepthScale * 100f)}%"
        }

    fun adjustLift(deltaM: Float) {
        trimLiftM = (trimLiftM + deltaM).coerceIn(-0.08f, 0.14f)
        fallbackSource?.adjustLift(deltaM)
    }

    fun adjustDepthScale(delta: Float) {
        trimDepthScale = (trimDepthScale + delta).coerceIn(0.70f, 1.45f)
        fallbackSource?.adjustDepthScale(delta)
    }

    private class PoseSample {
        var nanos: Long = 0L
        var pos: Vector3 = Vector3(0f, 1.55f, 0f)
        var rot: Quat = Quat(0f, 0f, 0f, 1f)
        var hasCamAnchor: Boolean = false
        var camPos: Vector3 = Vector3(0f, 1.55f, 0f)
        var camRot: Quat = Quat(0f, 0f, 0f, 1f)
    }

    private data class InterpolatedPose(
        val camPos: Vector3,
        val camRot: Quat,
        val hasCamAnchor: Boolean,
        val peakAngVelRadS: Float,
        val peakLinVelMS: Float
    )

    private class TrackSlot(val id: Int) {
        var active = false
        var mlTrackId = -1
        var matched: DetectionCandidate? = null
        var lastSeenNanos = 0L

        val fDepth = HeadRange()
        var lastU = 0f
        var lastV = 0f
        var lastWidth = 0f
        var rangeHoldUntil = 0L
        var previousYaw = 0f
        var previousRoll = 0f
        var previousPitch = 0f
        val yaw = HeadAngle(.082f)
        val pitch = HeadAngle(.060f)
        val roll = HeadAngle(.065f)
        var cameraAxis = Vector3(0f, 0f, 1f)
        val follow = HeadFollow()
        val ear = EarAnchor()
        val earFollow = HeadFollow()
        var profileMix = 0f
        var epoch = 0
        val confirmation = FaceConfirmation()
        val patch = CrownPatch(IMG_W, IMG_H)
        val stillness = HeadStillness(IMG_W, IMG_H)
        val pivot = WearPivot()
        var stillFrame = false
        var patchTracked = false
        var occluded = false
        val isLocked get() = !follow.moving
        var smoothRot: Quat = Quat(0f, 0f, 0f, 1f)
        var scale = 1f
        var confidence = 1f
        var sizeSamples = 0
        var capture = 0L
        val outX get() = follow.x
        val outY get() = follow.y
        val outZ get() = follow.z
    }

    private class DetectionCandidate(
        val mlTrackId: Int,
        val fhU: Float,
        val fhV: Float,
        val boxDepth: Float,
        val boxWidth: Float,
        val centerV: Float,
        val verticalSpan: Float,
        val leftEar: android.graphics.PointF?,
        val rightEar: android.graphics.PointF?,
        val camYawRad: Float,
        val camPitchRad: Float,
        val camRollRad: Float,
        val stereo: Float,
        val sizeEstimate: Float,
        val screenArea: Float,
        val roughWorldPos: Vector3
    )

    private val poseLock = Any()
    private val poseRing = Array(160) { PoseSample() }
    private var poseHead = 0
    private var poseCount = 0

    @Volatile private var latestCamAnchorValid = false
    @Volatile private var latestCamAnchorPos = Vector3(0f, 1.55f, 0f)
    @Volatile private var latestCamAnchorRot = Quat(0f, 0f, 0f, 1f)

    fun updateCameraAnchorPose(pos: Vector3, rot: Quat, valid: Boolean) {
        latestCamAnchorPos = pos
        latestCamAnchorRot = rot
        latestCamAnchorValid = valid
    }

    private val trackLock = Any()
    private val slots = Array(SimFrame.MAX_TARGETS) { TrackSlot(it) }

    private val detector: FaceDetector = FaceDetection.getClient(
        FaceDetectorOptions.Builder()
            .setPerformanceMode(FaceDetectorOptions.PERFORMANCE_MODE_FAST)
            .setLandmarkMode(FaceDetectorOptions.LANDMARK_MODE_ALL)
            .setMinFaceSize(0.042f)
            .enableTracking()
            .build()
    )

    // Reusable 640x480 buffers (zero per-frame heap allocations!)
    private val rgbBytes = ByteArray(IMG_W * IMG_H * 3)
    private val argbPixels = IntArray(IMG_W * IMG_H)
    private val detectBitmap = Bitmap.createBitmap(IMG_W, IMG_H, Bitmap.Config.ARGB_8888)
    private val camMatBuf = FloatArray(9)

    private var loggedIntrinsics = false
    @Volatile private var diagSnapRequested = false

    @Volatile private var earDisplay: Boolean? = null
    @Volatile private var compareUntil = 0L
    fun compareEars(displayB: Boolean) {
        earDisplay = displayB
        compareUntil = System.nanoTime() + 45_000_000_000L
        Log.i(TAG, "FitAB displayB=$displayB")
    }

    fun requestDiagSnap() {
        diagSnapRequested = true
    }

    fun start() {
        if (closed || workerJob != null) return
        paused = false
        workerJob = scope.launch {
            runSpatialMLLoop()
        }
    }

    fun onPause() {
        paused = true
        silhouettes=emptyList()
        synchronized(poseLock) { poseCount = 0; poseHead = 0 }
        fallbackSource?.onPause()
    }

    fun onResume() {
        if (closed) return
        paused = false
        fallbackSource?.onResume()
    }

    private fun activateFallback(reason: String) {
        if (closed || usingFallback) return
        Log.w(TAG, "SpatialML unavailable ($reason) -> falling back to calibrated Camera2 VST tracker")
        usingFallback = true
        val fb = VstCameraHeadSource(context)
        fallbackSource = fb
        if (!paused) fb.start()
    }

    private suspend fun runSpatialMLLoop() {
        var session: SpatialMLSession? = null
        try {
            activeMode = "连接 SpatialML 相机中"
            val instance = SpatialMLInstance.create(appContext)
            var waitMs = 0
            while (!instance.ready && waitMs < 6000 && !closed && scope.isActive) {
                delay(50)
                waitMs += 50
            }
            if (!instance.ready) {
                activateFallback("SpatialMLInstance not ready after ${waitMs}ms")
                return
            }

            session = instance.createSession(
                SpatialMLSession.InitInfo(
                    imageWidth = IMG_W,
                    imageHeight = IMG_H,
                    containerWidth = 0,
                    containerHeight = 0,
                    containerDepth = 0,
                    containerType = SpatialMLSession.ContainerType.DISABLED
                )
            )
            if (session == null) {
                activateFallback("createSession returned null")
                return
            }
            Log.i(TAG, "SpatialML 6-DoF world-locked VST session created (${IMG_W}x${IMG_H})")

            val gLeftImg = session.newGlobalTensor(
                Tensor.MultiDimensionalInitInfo(Tensor.DataType.Image.R8G8B8_U, intArrayOf(IMG_H, IMG_W))
            )
            val gCamMatrix = session.newGlobalTensor(
                Tensor.MultiDimensionalInitInfo(Tensor.DataType.FLOAT32, intArrayOf(3, 3), 1)
            )

            val capturePipeline = session.newPipeline()
            val cLeft = capturePipeline.newPlaceholderLike(gLeftImg)
            val gRight = session.newGlobalTensor(gLeftImg.config)
            val gStamp = session.newGlobalTensor(Tensor.TimeStampInitInfo())
            val cRight = capturePipeline.newPlaceholderLike(gRight)
            val cTime = capturePipeline.newPlaceholderLike(gStamp)
            val cMat = capturePipeline.newPlaceholderLike(gCamMatrix)
            capturePipeline.rectifiedVSTAccess(cRight, cLeft, cTime, cMat)
            val liveSession = session
            var stereo = runCatching { StereoRange(liveSession, gLeftImg, gRight, gStamp, gCamMatrix) }
                .onFailure { Log.w(TAG, "stereo unavailable: $it") }.getOrNull()
            var lastStampLo = 0L
            var lastStampHi = 0L
            var stampEnabled = true
            val captureBindings = mapOf(
                cLeft to gLeftImg, cRight to gRight, cTime to gStamp,
                cMat to gCamMatrix
            )

            var prevTask: Pipeline.RunTask? = null
            var consecutiveErrors = 0
            activeMode = "SpatialML 已就绪"

            while (!closed && scope.isActive) {
                if (paused) {
                    delay(80)
                    continue
                }
                val frameStartNanos = System.nanoTime()
                try {
                    val capTask = capturePipeline.submit(captureBindings, null, prevTask)
                    prevTask = capTask

                    var readOk = false
                    gLeftImg.readbackContentSuspend().use { content ->
                        val buf = content.buffer.duplicate()
                        buf.rewind()
                        if (buf.remaining() >= rgbBytes.size) {
                            buf.get(rgbBytes, 0, rgbBytes.size)
                            readOk = true
                        }
                    }
                    val readDoneNanos = System.nanoTime()
                    var captureNanos = readDoneNanos - EXPOSURE_LAG_NANOS
                    if (stampEnabled) {
                        try {
                            gStamp.readbackContentSuspend().use { content ->
                                val data = content.buffer.duplicate().order(ByteOrder.nativeOrder())
                                data.rewind()
                                if (data.remaining() >= 16) {
                                    val lo = data.long
                                    val hi = data.long
                                    if (framesProcessed < 2) Log.i(TAG, "exposure lo=$lo hi=$hi now=$readDoneNanos")
                                    if ((lo != 0L || hi != 0L) && lo == lastStampLo && hi == lastStampHi) readOk = false
                                    lastStampLo = lo
                                    lastStampHi = hi
                                    val exposed = ExposureClock.resolve(lo, hi, readDoneNanos)
                                    if (exposed != null) {
                                        if (readDoneNanos - exposed > 150_000_000L) readOk = false
                                        captureNanos = exposed
                                    }
                                }
                            }
                        } catch (e: Exception) {
                            stampEnabled = false
                            Log.w(TAG, "camera time unavailable: ${e.message}")
                        }
                    }

                    if (!readOk) {
                        delay(15)
                        continue
                    }

                    // Read & cache factory 3x3 intrinsic matrix K once
                    var fx = cachedFx
                    var fy = cachedFy
                    var cx = cachedCx
                    var cy = cachedCy
                    if (!loggedIntrinsics) {
                        gCamMatrix.readbackContentSuspend().use { content ->
                            val buf = content.buffer.duplicate().order(ByteOrder.nativeOrder())
                            buf.rewind()
                            if (buf.remaining() >= 9 * Float.SIZE_BYTES) {
                                for (i in 0 until 9) camMatBuf[i] = buf.float
                                val kFx = camMatBuf[0]
                                val kCx = camMatBuf[2]
                                val kFy = camMatBuf[4]
                                val kCy = camMatBuf[5]
                                if (kFx.isFinite() && kFy.isFinite() && kFx > 80f && kFy > 80f &&
                                    kCx.isFinite() && kCy.isFinite() && kCx > 20f && kCy > 20f
                                ) {
                                    cachedFx = kFx; cachedFy = kFy; cachedCx = kCx; cachedCy = kCy
                                    fx = kFx; fy = kFy; cx = kCx; cy = kCy
                                    loggedIntrinsics = true
                                    Log.i(
                                        TAG,
                                        "SpatialML factory K (${IMG_W}x${IMG_H}): " +
                                            "fx=${"%.2f".format(fx)} fy=${"%.2f".format(fy)} " +
                                            "cx=${"%.2f".format(cx)} cy=${"%.2f".format(cy)}"
                                    )
                                }
                            }
                        }
                    }

                    // Lookup interpolated exposure-time pose + PEAK HMD angular/linear velocity over capture window!
                    val pose = lookupInterpolatedPose(captureNanos)
                    if (pose == null) { delay(8); continue }
                    val angVel = pose.peakAngVelRadS
                    val linVel = pose.peakLinVelMS

                    // Capture-window whip gate: covers both active head-shake AND post-shake frames exposed during shake!
                    val angTrust = when {
                        angVel >= HMD_WHIP_FREEZE_RAD_S -> 0f
                        angVel <= HMD_STILL_RAD_S -> 1f
                        else -> {
                            val u = (angVel - HMD_STILL_RAD_S) / (HMD_WHIP_FREEZE_RAD_S - HMD_STILL_RAD_S)
                            (1f - u) * (1f - u)
                        }
                    }
                    val linTrust = when {
                        linVel >= 0.85f -> 0.15f
                        linVel <= 0.25f -> 1f
                        else -> 1f - 0.85f * ((linVel - 0.25f) / 0.60f)
                    }
                    val motionTrust = angTrust * linTrust

                    if (motionTrust <= 0.01f && activeFaceCount > 0) {
                        // Keep world-locked wearers solidly anchored via PICO 90 Hz SLAM during head whip!
                        pruneExpiredSlots(System.nanoTime(), pose)
                        delay(10)
                        continue
                    }

                    // Pack RGB8 -> ARGB_8888 Bitmap & run ML Kit multi-face crowd detector
                    var srcIdx = 0
                    val totalPx = IMG_W * IMG_H
                    for (p in 0 until totalPx) {
                        val r = rgbBytes[srcIdx++].toInt() and 0xFF
                        val g = rgbBytes[srcIdx++].toInt() and 0xFF
                        val b = rgbBytes[srcIdx++].toInt() and 0xFF
                        argbPixels[p] = (0xFF shl 24) or (r shl 16) or (g shl 8) or b
                    }
                    detectBitmap.setPixels(argbPixels, 0, IMG_W, 0, 0, IMG_W, IMG_H)

                    val inputImg = InputImage.fromBitmap(detectBitmap, 0)
                    val rawFaces: List<Face> = runCatching { Tasks.await(detector.process(inputImg)) }
                        .getOrDefault(emptyList())
                    framesProcessed++
                    consecutiveErrors = 0

                    if (framesProcessed % 120 == 0) Log.i(TAG, "Vision frames=$framesProcessed detections=${rawFaces.size} lagMs=${(readDoneNanos-captureNanos)/1000000}")
                    crowns.offer(argbPixels,captureNanos,rawFaces.isNotEmpty())
                    updateCrowns(captureNanos,pose,fx,fy,cx,cy,if(rawFaces.isEmpty())stereo else null,capTask)
                    if (rawFaces.isEmpty() && activeFaceCount == 0) {
                        pruneExpiredSlots(System.nanoTime(), pose)
                        val elapsedMs = (System.nanoTime() - frameStartNanos) / 1_000_000L
                        delay((TARGET_FRAME_MS - elapsedMs).coerceAtLeast(3L))
                        continue
                    }

                    val camStagePos = pose.camPos
                    val camStageRot = pose.camRot
                    val mountX = if (pose.hasCamAnchor) 0f else FALLBACK_LEFT_CAM_X_M
                    val mountY = if (pose.hasCamAnchor) 0f else FALLBACK_LEFT_CAM_Y_M
                    val curLiftM = trimLiftM
                    val curDepthScale = trimDepthScale

                    // Build 6-DoF candidates for ALL detected people in the crowd
                    val candidates = ArrayList<DetectionCandidate>(rawFaces.size)
                    for (face in rawFaces) {
                        val box = face.boundingBox
                        val bw = box.width().toFloat()
                        val bh = box.height().toFloat()
                        if (bw < 14f || bh < 14f) continue
                        // Reject border-clipped partial faces (edge crops distort box/landmarks)
                        if (box.left < 7 || box.right > IMG_W - 7 || box.top < 5 || box.bottom > IMG_H - 5) continue

                        val leftEye = face.getLandmark(FaceLandmark.LEFT_EYE)?.position
                        val rightEye = face.getLandmark(FaceLandmark.RIGHT_EYE)?.position
                        val noseBase = face.getLandmark(FaceLandmark.NOSE_BASE)?.position
                        val mouthBot = face.getLandmark(FaceLandmark.MOUTH_BOTTOM)?.position
                        val leftCheek = face.getLandmark(FaceLandmark.LEFT_CHEEK)?.position
                        val rightCheek = face.getLandmark(FaceLandmark.RIGHT_CHEEK)?.position

                        if (bh / bw !in .65f..1.75f || noseBase == null ||
                            (mouthBot == null && leftCheek == null && rightCheek == null)) continue
                        val trackedId = face.trackingId
                        val knownProfile = abs(face.headEulerAngleY) > 34f && trackedId != null && synchronized(trackLock) {
                            slots.any { it.active && it.confirmation.ready && it.mlTrackId == trackedId &&
                                captureNanos - it.capture in 1..350_000_000L }
                        }
                        // A nose and one eye can maintain a confirmed track, never acquire one.
                        val eyeMidX: Float
                        val eyeMidY: Float
                        val eyePx: Float
                        if (leftEye != null && rightEye != null) {
                            eyeMidX = (leftEye.x + rightEye.x) * .5f
                            eyeMidY = (leftEye.y + rightEye.y) * .5f
                            eyePx = hypot(rightEye.x - leftEye.x, rightEye.y - leftEye.y)
                            if (eyePx < (if (knownProfile) 4f else 7f)) continue
                        } else {
                            if (!knownProfile) continue
                            val eye = leftEye ?: rightEye ?: continue
                            val sign = if (face.headEulerAngleY > 0f) 1f else -1f
                            eyePx = bw * .14f
                            eyeMidX = eye.x + sign * eyePx * .5f
                            eyeMidY = eye.y
                        }
                        if (eyeMidX !in 0f..IMG_W.toFloat() || eyeMidY !in 0f..IMG_H.toFloat() ||
                            abs(eyeMidX - box.exactCenterX()) > bw * .60f ||
                            abs(eyeMidY - box.exactCenterY()) > bh * .60f || !eyePx.isFinite()) continue
                        val eyeToNosePx = hypot(noseBase.x - eyeMidX, noseBase.y - eyeMidY)
                        val maxSpan = if (knownProfile) maxOf(eyePx * 1.50f, .38f * bh) else eyePx * 1.50f
                        if (eyeToNosePx < eyePx * .20f || eyeToNosePx > maxSpan) continue

                        // Full 3-axis head Euler angles from ML Kit (radians, verified right-handed signs!)
                        // ML Kit official conventions:
                        //   X (pitch): + looking UP (chin up, head_fwd.y > 0) — 0.78x damped to prevent ML Kit pitch overshoot
                        //   Y (yaw):   + turned toward camera RIGHT (+X, head_fwd.x > 0)
                        //   Z (roll):  + rotated CCW in image (top of head tilted LEFT, -X)
                        val pitchRad = (face.headEulerAngleX * (PI / 180.0) * 0.78).toFloat().coerceIn(-0.65f, 0.65f)
                        val yawRad = (face.headEulerAngleY * (PI / 180.0)).toFloat().coerceIn(-1.24f, 1.24f)
                        val rollRad = (face.headEulerAngleZ * (PI / 180.0)).toFloat().coerceIn(-0.95f, 0.95f)

                        val yawCos = cos(abs(yawRad)).coerceAtLeast(0.55f)
                        val pitchCos = cos(abs(pitchRad)).coerceAtLeast(0.62f)
                        val yawW = yawCos * yawCos
                        val pitchW = pitchCos * pitchCos

                        var depthSum = 0f
                        var weightSum = 0f

                        // Cue 1: Rigid inter-pupillary distance (IPD), yaw-compensated
                        run {
                            val w = 0.42f * yawW
                            depthSum += (fx * (ADULT_IPD_M * yawCos) / eyePx) * w
                            weightSum += w
                        }

                        // Cue 2: Eye-midpoint to nose-base (vertical, pitch-compensated!)
                        if (eyeToNosePx >= 4f) {
                            val w = 0.22f * pitchW
                            depthSum += (fy * (ADULT_EYE_TO_NOSE_M * pitchCos) / eyeToNosePx) * w
                            weightSum += w
                        }

                        // Cue 3: Eye-midpoint to lower lip / mouth bottom (longer vertical span -> lower pixel noise!)
                        if (mouthBot != null) {
                            val em = hypot(mouthBot.x - eyeMidX, mouthBot.y - eyeMidY)
                            if (em >= 7f) {
                                val w = 0.16f * pitchW
                                depthSum += (fy * (ADULT_EYE_TO_MOUTH_M * pitchCos) / em) * w
                                weightSum += w
                            }
                        }

                        // Cue 4: Cheek-to-cheek rigid midface span (yaw-compensated)
                        if (leftCheek != null && rightCheek != null) {
                            val ck = hypot(rightCheek.x - leftCheek.x, rightCheek.y - leftCheek.y)
                            if (ck >= 8f) {
                                val w = 0.10f * yawW
                                depthSum += (fx * (ADULT_CHEEK_SPAN_M * yawCos) / ck) * w
                                weightSum += w
                            }
                        }

                        // Cue 5: Bounding box width (stabilizer)
                        val boxCos = yawCos.coerceAtLeast(0.72f)
                        val wBox = 0.10f * yawW
                        depthSum += (fx * (ADULT_FACE_WIDTH_M * boxCos) / bw) * wBox
                        weightSum += wBox

                        val rawDepth = ((depthSum / weightSum.coerceAtLeast(1e-4f)) * curDepthScale)
                            .coerceIn(0.45f, 5.50f)

                        // Calibrated ML face crop: ~76 px·m at 407 px focal length on Space Pro.
                        val boxDepth = (fx * .188f * curDepthScale / bw).coerceIn(.35f, 5.50f)

                        // Sample one face per capture, cycling in a crowd. Uncertain range never replaces a good one.
                        var measured = 0f
                        if (stereo != null && rawFaces[framesProcessed % rawFaces.size] === face) {
                            try {
                                val value = stereo.measure(eyeMidX, eyeMidY, eyePx, capTask)
                                if (value * curDepthScale in boxDepth * .76f..boxDepth * 1.26f) measured = value * curDepthScale
                            } catch (e: Exception) {
                                stereo = null
                                Log.w(TAG, "stereo probe failed: $e")
                            }
                        }
                        val sizeFit = if (measured > 0f && abs(yawRad) < .52f && abs(pitchRad) < .45f)
                            HeadSizing.estimate(eyePx, bw, fx, yawCos, measured / curDepthScale)
                        else 0f
                        if (framesProcessed % 30 == 0) Log.i(TAG,
                            "Fit eye=$eyePx box=$bw mono=$rawDepth stereo=$measured size=$sizeFit ageMs=${(System.nanoTime() - captureNanos)/1000000} anchor=${pose.hasCamAnchor}")
                        val fhU = eyeMidX
                        val fhV = eyeMidY

                        // Quick rough world position for slot matching & crowd gaze scoring
                        val roughWorld = projectForeheadToWorld(
                            fhU, fhV, HeadRange.initial(boxDepth, measured), fx, fy, cx, cy,
                            mountX, mountY, curLiftM,
                            yawRad, pitchRad, rollRad,
                            camStagePos, camStageRot
                        ).first

                        candidates.add(
                            DetectionCandidate(
                                mlTrackId = face.trackingId ?: -1,
                                fhU = fhU,
                                fhV = fhV,
                                stereo = measured,
                                sizeEstimate = sizeFit,
                                boxDepth = boxDepth,
                                boxWidth = bw,
                                centerV = box.exactCenterY(),
                                verticalSpan = if (mouthBot != null)
                                    (hypot(mouthBot.x-eyeMidX,mouthBot.y-eyeMidY)/pitchCos.coerceAtLeast(.8f))
                                        .takeIf { it in bw*.15f..bw*.85f } ?: 0f else 0f,
                                leftEar = face.getLandmark(FaceLandmark.LEFT_EAR)?.position,
                                rightEar = face.getLandmark(FaceLandmark.RIGHT_EAR)?.position,
                                camYawRad = yawRad,
                                camPitchRad = pitchRad,
                                camRollRad = rollRad,
                                screenArea = (bw * bh) / (IMG_W * IMG_H).toFloat(),
                                roughWorldPos = roughWorld
                            )
                        )
                    }

                    if (candidates.isEmpty() && activeFaceCount == 0) {
                        pruneExpiredSlots(System.nanoTime(), pose)
                        continue
                    }

                    updateCrowdSlots(
                        captureNanos = captureNanos,
                        nowNanos = System.nanoTime(),
                        motionTrust = motionTrust,
                        candidates = candidates,
                        fx = fx, fy = fy, cx = cx, cy = cy,
                        mountX = mountX, mountY = mountY, curLiftM = curLiftM,
                        camStagePos = camStagePos, camStageRot = camStageRot,
                        pose = pose
                    )

                    if (activeFaceCount > 0 && framesProcessed % 5 == 0) {
                        // Detector order can change while two people cross. Compare
                        // each depth only with the exact crop that fed that slot.
                        val cursor = (framesProcessed / 5 % slots.size).toInt()
                        val s0 = slots[cursor].takeIf { it.active } ?: slots.firstOrNull { it.active }
                        val c0 = s0?.matched?.takeIf { s0.capture == captureNanos && !s0.patchTracked }
                        if (s0 != null) {
                            val yDeg = if (c0 != null) c0.camYawRad * 57.296f else 0f
                            val pDeg = if (c0 != null) c0.camPitchRad * 57.296f else 0f
                            val rDeg = if (c0 != null) c0.camRollRad * 57.296f else 0f
                            Log.i(
                                TAG,
                                "SpatialML 6DoF active=$activeFaceCount slot=${s0.id} track=${s0.mlTrackId} hold=${captureNanos < s0.rangeHoldUntil} locked=${s0.isLocked} still=${s0.stillFrame} yawOnly=${s0.pivot.pinXZ} rangeMove=${s0.pivot.travelling} h=${s0.pivot.y} trust=${"%.2f".format(motionTrust)} " +
                                    "angV=${"%.2f".format(angVel)} d=${"%.3f".format(s0.fDepth.value)} " +
                                    "ypr=(${"%.0f".format(yDeg)},${"%.0f".format(pDeg)},${"%.0f".format(rDeg)}) " +
                                    "box=${"%.3f".format(c0?.boxDepth ?: 0f)} filteredYpr=(${(s0.yaw.value*57.296f).toInt()},${(s0.pitch.value*57.296f).toInt()},${(s0.roll.value*57.296f).toInt()}) pos=(${"%.3f".format(s0.outX)},${"%.3f".format(s0.outY)},${"%.3f".format(s0.outZ)}) " +
                                    "ready=${s0.confirmation.ready} patch=${s0.patchTracked} scale=${"%.3f".format(s0.scale)} samples=${s0.sizeSamples} recover=${s0.pivot.recovering} span=${c0?.verticalSpan} stereo=${c0?.stereo} ageMs=${(System.nanoTime()-s0.capture)/1000000}"
                            )
                        }
                    }

                    if (diagSnapRequested) {
                        diagSnapRequested = false
                        saveDiagOverlaySnap(fx, fy, cx, cy, camStagePos, camStageRot, candidates)
                    }
                } catch (e: Exception) {
                    consecutiveErrors++
                    Log.w(TAG, "SpatialML frame error #$consecutiveErrors: ${e.message}")
                    if (consecutiveErrors >= 8) {
                        activateFallback("consecutive errors: ${e.message}")
                        return
                    }
                    delay(80)
                }

                val elapsedMs = (System.nanoTime() - frameStartNanos) / 1_000_000L
                delay((TARGET_FRAME_MS - elapsedMs).coerceAtLeast(3L))
            }
        } catch (e: Throwable) {
            activateFallback("init exception: ${e.javaClass.simpleName}: ${e.message}")
        } finally {
            session = null
        }
    }

    /**
     * Exact 6-DoF skull projection matching live_mr_player.py:
     * Computes full camera-space 3x3 head basis `R_cam = R_yaw * R_pitch * R_roll` (where head_fwd points toward camera +Z),
     * steps `-head_fwd * skullBack + head_up * lift` in full 3D, and composes `R_world = R_camToStage * R_cam`
     * so BOTH the person's pitch (looking down at phone / laughing) AND YOUR HMD tilt are handled with exact 3D math!
     */
    private fun projectForeheadToWorld(
        fhU: Float,
        fhV: Float,
        depth: Float,
        fx: Float,
        fy: Float,
        cx: Float,
        cy: Float,
        mountX: Float,
        mountY: Float,
        curLiftM: Float,
        yawRad: Float,
        pitchRad: Float,
        rollRad: Float,
        camStagePos: Vector3,
        camStageRot: Quat,
        size: Float = 1f
    ): Pair<Vector3, Quat> {
        // 1. Construct camera-space 3x3 head rotation matrix R_cam (columns: right, up, forward-toward-viewer)
        // Base facing-viewer head basis in right-handed camera frame (+X right, +Y up, -Z camera look):
        // When person faces camera straight on: head_fwd = (0, 0, +1), head_up = (0, +1, 0), head_right = (+1, 0, 0)
        val basis = HeadBasis(yawRad, pitchRad, rollRad)
        // One rigid offset from the eyes to the centre of the brim. Avoid counting roll and
        // perspective twice by lifting in 3D only, including at oblique viewing angles.
        val skullBack = SKULL_BACK_OFFSET_M * size
        val lift = curLiftM * size
        // The close-up alignment adjustment was measured at arm's length.
        // Taper it out with filtered depth. At range keep the projected
        // forehead anchor from drifting up when it lies below the optical axis.
        val remote = HeadSizing.remoteWeight(depth)
        val xCamFh = (fhU - cx) * depth / fx + mountX + PROJECTION_TRIM_X_M*(1f-remote)
        val rayY = (cy - fhV) / fy
        val yCamFh = rayY * depth + mountY +
            remote * rayY.coerceIn(-.22f,0f) * skullBack * basis.r22
        val zCamFh = -depth

        val camSkull = Vector3(
            xCamFh - basis.r02 * skullBack + basis.r01 * lift,
            yCamFh - basis.r12 * skullBack + basis.r11 * lift,
            zCamFh - basis.r22 * skullBack + basis.r21 * lift
        )

        val worldOff = rotateVec(camStageRot, camSkull)
        val worldPos = Vector3(
            camStagePos.x + worldOff.x,
            camStagePos.y + worldOff.y,
            camStagePos.z + worldOff.z
        )

        // 3. Transform camera-space head basis into Stage world space -> exact 6-DoF quaternion!
        val qCamHead = with(basis) { mat3ToQuat(r00, r01, r02, r10, r11, r12, r20, r21, r22) }
        val worldRot = normalizeQuat(mulQuat(camStageRot, qCamHead))
        return worldPos to worldRot
    }

    private fun updateCrowdSlots(
        captureNanos: Long,
        nowNanos: Long,
        motionTrust: Float,
        candidates: List<DetectionCandidate>,
        fx: Float, fy: Float, cx: Float, cy: Float,
        mountX: Float, mountY: Float, curLiftM: Float,
        camStagePos: Vector3, camStageRot: Quat,
        pose: InterpolatedPose
    ) {
        synchronized(trackLock) {
            fun faceHeight(c: DetectionCandidate, d: Float): Float {
                val p = Vector3((c.fhU-cx)*d/fx + mountX, (cy-c.centerV)*d/fy + mountY, -d)
                return camStagePos.y + rotateVec(camStageRot,p).y
            }
            fun observe(sl: TrackSlot, cand: DetectionCandidate) {
                sl.matched = cand
                val stablePair=cand.mlTrackId>=0 && sl.mlTrackId==cand.mlTrackId &&
                    motionTrust>.5f && cand.boxWidth in sl.lastWidth*.72f..sl.lastWidth*1.4f &&
                    hypot(cand.fhU-sl.lastU,cand.fhV-sl.lastV)<.58f*sl.lastWidth
                sl.confirmation.observe(captureNanos, cand.camYawRad, cand.camRollRad,stablePair)
                sl.patchTracked = false
                sl.lastU = cand.fhU
                sl.lastV = cand.fhV
                sl.lastWidth = cand.boxWidth
                sl.previousYaw = cand.camYawRad
                sl.previousPitch = cand.camPitchRad
                sl.previousRoll = cand.camRollRad
                sl.patch.remember(argbPixels, captureNanos,
                    cand.fhU - sin(cand.camYawRad) * .34f * cand.boxWidth,
                    cand.fhV - .11f * cand.boxWidth, cand.boxWidth, cand.fhU, cand.fhV)
            }
            val matchedCand = BooleanArray(candidates.size)
            val matchedSlot = BooleanArray(slots.size)

            // Reserve a detection with an existing ID before matching unclaimed nearby slots.
            for (sIdx in slots.indices) {
                val sl = slots[sIdx]
                if (!sl.active) continue
                var bestC = -1
                if (sl.mlTrackId >= 0) {
                    for (cIdx in candidates.indices) {
                        if (!matchedCand[cIdx] && candidates[cIdx].mlTrackId == sl.mlTrackId) {
                            bestC = cIdx
                            break
                        }
                    }
                }
                // A rapid lean can change the detector ID. Match the image track
                // before unprojecting a foreshortened box into another depth layer.
                if (bestC < 0 && candidates.size == 1 && !matchedCand[0] &&
                    slots.count { it.active && it.confirmation.ready } == 1 &&
                    sl.confirmation.ready && nowNanos-sl.lastSeenNanos < 650_000_000L) {
                    val face = candidates[0]
                    val radius = maxOf(sl.lastWidth,face.boxWidth)
                    if (hypot(face.fhU-sl.lastU,face.fhV-sl.lastV) < radius*1.12f &&
                        face.boxWidth in sl.lastWidth*.5f..sl.lastWidth*2f &&
                        (face.mlTrackId < 0 || slots.none { it.active && it.mlTrackId==face.mlTrackId })) bestC = 0
                }
                if (bestC < 0) {
                    var bestDist = 0.47f
                    for (cIdx in candidates.indices) {
                        if (matchedCand[cIdx]) continue
                        val identity = candidates[cIdx].mlTrackId
                        if (identity >= 0 && slots.any { it.active && it.mlTrackId == identity }) continue
                        val p = candidates[cIdx].roughWorldPos
                        val dx = p.x - sl.outX
                        val dy = p.y - sl.outY
                        val dz = p.z - sl.outZ
                        val dist = sqrt(dx * dx + dy * dy + dz * dz)
                        if (dist < bestDist) {
                            bestDist = dist
                            bestC = cIdx
                        }
                    }
                }
                if (bestC >= 0) {
                    matchedCand[bestC] = true
                    matchedSlot[sIdx] = true
                    sl.occluded = false
                    val cand = candidates[bestC]
                    val dtSec = ((nowNanos - sl.lastSeenNanos) * 1e-9f).coerceIn(0.01f, 0.25f)

                    if (captureNanos <= sl.capture) continue
                    // Only a confirmed, stationary camera/face pair may hold pose. The
                    // texture test has a fixed keyframe, so even a slow drift unlocks it.
                    val oldDepth = sl.fDepth.value
                    val corrected = sl.pivot.recoverRange(captureNanos,oldDepth,cand.boxDepth,
                        cand.verticalSpan,cand.stereo,!sl.patchTracked && motionTrust >= .60f)
                    val rangeStep = corrected-oldDepth
                    val canHold = rangeStep == 0f && !sl.pivot.rising && sl.confirmation.ready && !sl.patchTracked && sl.isLocked &&
                        pose.peakAngVelRadS < .045f && pose.peakLinVelMS < .035f &&
                        sl.mlTrackId == cand.mlTrackId && sl.profileMix <= .001f
                    if (!canHold) sl.stillness.reset()
                    sl.stillFrame = canHold && sl.stillness.stationary(argbPixels, captureNanos,
                        cand.fhU - sin(cand.camYawRad) * .21f * cand.boxWidth,
                        cand.fhV - .015f * cand.boxWidth, cand.boxWidth)
                    if (sl.stillFrame) {
                        sl.follow.reset(sl.outX,sl.outY,sl.outZ,captureNanos)
                        val b = sl.earFollow
                        b.reset(b.x,b.y,b.z,captureNanos)
                        observe(sl, cand)
                        sl.capture = captureNanos
                        sl.lastSeenNanos = nowNanos
                        continue
                    }
                    sl.yaw.update(cand.camYawRad, dtSec, motionTrust)
                    sl.pivot.observeYaw(captureNanos, sl.yaw.value)
                    if (!sl.pivot.turning && cand.sizeEstimate > 0f && motionTrust > .7f && sl.sizeSamples < 16 &&
                        abs(cand.stereo - sl.fDepth.value) < .065f) {
                        val amount = if (sl.sizeSamples < 8) .16f else .022f
                        sl.scale += (cand.sizeEstimate - sl.scale).coerceIn(-.06f, .06f) * amount
                        sl.sizeSamples++
                    }
                    val angularStep = maxOf(abs(cand.camYawRad-sl.previousYaw),
                        abs(cand.camPitchRad-sl.previousPitch),abs(cand.camRollRad-sl.previousRoll))
                    val sideStep = hypot(cand.fhU-sl.lastU, cand.fhV-sl.lastV) /
                        sl.lastWidth.coerceAtLeast(12f)
                    if (angularStep>.135f || sideStep>.105f || sl.patchTracked ||
                        captureNanos-sl.capture>135_000_000L) sl.rangeHoldUntil = captureNanos+210_000_000L
                    val oblique = abs(cand.camYawRad)>.59f || abs(cand.camPitchRad)>.44f ||
                        abs(cand.camRollRad)>.4f
                    val rangeChange = sl.pivot.allowRange(captureNanos,sl.fDepth.value,
                        cand.boxDepth,cand.verticalSpan,cand.stereo,
                        sl.patchTracked || angularStep>.25f || sideStep>.16f || motionTrust<.60f)
                    val smoothDepth = if (rangeStep != 0f) {
                        // Only world distance changes. Hat, head mask and FX share the same
                        // projection, so applying an extra 1/d scale would shrink them twice.
                        sl.fDepth.reset(corrected,0f)
                        corrected
                    } else if (rangeChange) sl.fDepth.update(cand.boxDepth, cand.stereo,
                        dtSec, motionTrust, oblique, false) else sl.fDepth.value
                    // Treat small pitch/roll changes reported during a horizontal turn as cross-talk.
                    if (!sl.pivot.turning || abs(cand.camPitchRad-sl.pitch.value) > .235f)
                        sl.pitch.update(cand.camPitchRad, dtSec, motionTrust)
                    if (!sl.pivot.turning || abs(cand.camRollRad-sl.roll.value) > .235f)
                        sl.roll.update(cand.camRollRad, dtSec, motionTrust)
                    val (pos, rot) = projectForeheadToWorld(
                        cand.fhU, cand.fhV, smoothDepth, fx, fy, cx, cy,
                        mountX, mountY, curLiftM, sl.yaw.value, sl.pitch.value, sl.roll.value,
                        camStagePos, camStageRot, sl.scale
                    )
                    val pivot = sl.pivot
                    pivot.commit(nowNanos)
                    pivot.update(captureNanos,pos.y,faceHeight(cand,smoothDepth),pos.x-sl.outX,pos.z-sl.outZ,rangeStep)
                    if (pivot.pinXZ) {
                        sl.follow.reset(sl.outX,pivot.y,sl.outZ,captureNanos)
                    } else if (!sl.follow.advance(pos.x,pivot.y,pos.z,captureNanos,smoothDepth,motionTrust)) continue
                    // No second full pose solve during a yaw-only turn. Ear measurements
                    // may refine lateral placement on a moving profile, never its height.
                    if (pivot.pinXZ && nowNanos >= compareUntil && earDisplay != true) {
                        sl.earFollow.reset(sl.outX,pivot.y,sl.outZ,captureNanos)
                        sl.profileMix = 0f
                    } else {
                    val ear = sl.ear
                    ear.update(cand.fhU,cand.fhV,smoothDepth,sl.scale,fx,fy,cx,cy,
                        HeadBasis(sl.yaw.value,sl.pitch.value,sl.roll.value),
                        cand.leftEar?.x ?: Float.NaN,cand.leftEar?.y ?: Float.NaN,
                        cand.rightEar?.x ?: Float.NaN,cand.rightEar?.y ?: Float.NaN,
                        (captureNanos-sl.capture)*1e-9f,motionTrust)
                    val move = rotateVec(camStageRot, Vector3(ear.dx,ear.dy,0f))
                    val alt = sl.earFollow
                    if (!alt.advance(pos.x+move.x,pos.y+move.y,pos.z+move.z,captureNanos,smoothDepth,motionTrust))
                        alt.reset(sl.outX,sl.outY,sl.outZ,captureNanos)
                    // Fade in the ear correction only on a sustained, moving profile.
                    // A stationary head must not pick up changes in landmark confidence.
                    val gain = if (sl.follow.moving && ear.accepted != 0)
                        ((abs(sl.yaw.value) - .40f) * 3f).coerceIn(0f,1f) else 0f
                    val step = minOf(.35f,dtSec*6f)
                    sl.profileMix += (gain - sl.profileMix).coerceIn(-step, step)
                    if (nowNanos < compareUntil) {
                        val found = (if(cand.leftEar!=null) 1 else 0) + (if(cand.rightEar!=null) 2 else 0)
                        Log.i(TAG,"FitPair ${captureNanos/1000000} $sIdx ${cand.mlTrackId} $found ${ear.accepted} ${cand.camYawRad} " +
                            "${sl.outX} ${sl.outY} ${sl.outZ} ${alt.x} ${alt.y} ${alt.z} $smoothDepth")
                    }
                    }
                    observe(sl, cand)
                    sl.smoothRot = rot
                    sl.cameraAxis = rotateVec(camStageRot, Vector3(0f, 0f, 1f))
                    sl.capture = captureNanos
                    if (cand.mlTrackId >= 0) sl.mlTrackId = cand.mlTrackId
                    sl.lastSeenNanos = nowNanos
                }
            }

            // 2. Prioritize remaining crowd candidates by EYE-GAZE alignment first, then screen area!
            val unmatchedIndices = ArrayList<Int>(candidates.size)
            for (cIdx in candidates.indices) {
                if (!matchedCand[cIdx]) unmatchedIndices.add(cIdx)
            }
            if (unmatchedIndices.size > 1) {
                val gO = gazeOrigin
                val gD = gazeDir
                val useGaze = gazeValid
                unmatchedIndices.sortByDescending { idx ->
                    val c = candidates[idx]
                    val gazeBonus = if (useGaze) {
                        val vx = c.roughWorldPos.x - gO.x
                        val vy = c.roughWorldPos.y - gO.y
                        val vz = c.roughWorldPos.z - gO.z
                        val len = sqrt(vx * vx + vy * vy + vz * vz).coerceAtLeast(1e-3f)
                        ((vx * gD.x + vy * gD.y + vz * gD.z) / len).coerceAtLeast(0f)
                    } else {
                        0f
                    }
                    gazeBonus * 1.4f + c.screenArea * 2.0f
                }
            }

            for (cIdx in unmatchedIndices) {
                var freeIdx = -1
                for (sIdx in slots.indices) {
                    if (!slots[sIdx].active) { freeIdx = sIdx; break }
                }
                if (freeIdx < 0) {
                    var oldest = Long.MAX_VALUE
                    for (sIdx in slots.indices) {
                        if (!matchedSlot[sIdx] && slots[sIdx].lastSeenNanos < oldest &&
                            (!slots[sIdx].confirmation.ready || nowNanos - slots[sIdx].lastSeenNanos > 950_000_000L)) {
                            oldest = slots[sIdx].lastSeenNanos
                            freeIdx = sIdx
                        }
                    }
                }
                if (freeIdx >= 0) {
                    val cand = candidates[cIdx]
                    val initialDepth = HeadRange.initial(cand.boxDepth, cand.stereo)
                    val (pos, rot) = projectForeheadToWorld(
                        cand.fhU, cand.fhV, initialDepth, fx, fy, cx, cy,
                        mountX, mountY, curLiftM,
                        cand.camYawRad, cand.camPitchRad, cand.camRollRad,
                        camStagePos, camStageRot
                    )
                    val sl = slots[freeIdx]
                    sl.active = true
                    sl.mlTrackId = cand.mlTrackId
                    sl.occluded = false
                    sl.confirmation.reset()
                    observe(sl, cand)
                    sl.rangeHoldUntil = 0L
                    sl.fDepth.reset(cand.boxDepth, cand.stereo)
                    sl.yaw.reset(cand.camYawRad)
                    sl.pitch.reset(cand.camPitchRad)
                    sl.roll.reset(cand.camRollRad)
                    sl.cameraAxis = rotateVec(camStageRot, Vector3(0f, 0f, 1f))
                    sl.follow.reset(pos.x, pos.y, pos.z, captureNanos)
                    sl.pivot.reset(captureNanos,pos.y,faceHeight(cand,initialDepth),cand.camYawRad)
                    sl.pivot.resetRange(cand.boxDepth,cand.verticalSpan,initialDepth)
                    sl.ear.reset()
                    sl.profileMix = 0f
                    sl.epoch = sl.epoch % 8_000_000 + 1
                    sl.stillness.reset()
                    sl.stillFrame = false
                    sl.earFollow.reset(pos.x,pos.y,pos.z,captureNanos)
                    sl.smoothRot = rot
                    sl.scale = 1f
                    sl.capture = captureNanos
                    sl.sizeSamples = 0
                    sl.confidence = 1.0f
                    sl.lastSeenNanos = nowNanos
                    matchedSlot[freeIdx] = true
                }
            }

            // Preserve separate identities during crossings. Suppress ambiguous output until separated.
            for (sIdx in slots.indices) {
                val ghost = slots[sIdx]
                if (!ghost.active || matchedSlot[sIdx]) continue
                for (otherIdx in slots.indices) {
                    if (otherIdx == sIdx || !matchedSlot[otherIdx] || !slots[otherIdx].active ||
                        !slots[otherIdx].confirmation.ready) continue
                    val liveSlot = slots[otherIdx]
                    val gx = ghost.outX - liveSlot.outX
                    val gy = ghost.outY - liveSlot.outY
                    val gz = ghost.outZ - liveSlot.outZ
                    if (gx * gx + gy * gy + gz * gz < .16f * .16f) {
                        if (ghost.confirmation.ready && ghost.mlTrackId >= 0 &&
                            liveSlot.mlTrackId >= 0 && ghost.mlTrackId != liveSlot.mlTrackId) {
                            ghost.occluded = true
                            break
                        }
                        ghost.active = false
                        ghost.mlTrackId = -1
                        break
                    }
                }
            }

            // Require new image evidence on each missed frame. Never estimate
            // new depth or angles from a 2D patch.
            for (i in slots.indices) {
                val sl = slots[i]
                if (!sl.active || !sl.confirmation.ready || sl.occluded || matchedSlot[i] || motionTrust < .8f || captureNanos <= sl.capture) continue
                if (!sl.patch.match(argbPixels, captureNanos)) continue
                val depth = sl.fDepth.value
                val (p, q) = projectForeheadToWorld(
                    sl.patch.u, sl.patch.v, depth, fx, fy, cx, cy, mountX, mountY, curLiftM,
                    sl.yaw.value, sl.pitch.value, sl.roll.value, camStagePos, camStageRot, sl.scale
                )
                if (sl.follow.advance(p.x, sl.pivot.y, p.z, captureNanos, depth, motionTrust)) {
                    val move = rotateVec(camStageRot,Vector3(sl.ear.dx,sl.ear.dy,0f))
                    sl.earFollow.advance(p.x+move.x,p.y+move.y,p.z+move.z,captureNanos,depth,motionTrust)
                    sl.smoothRot = q
                    sl.capture = captureNanos
                    sl.patchTracked = true
                    sl.stillFrame = false
                    sl.stillness.reset()
                    sl.lastSeenNanos = nowNanos
                }
            }
            pruneExpiredSlotsLocked(nowNanos, pose)
        }
    }

    private fun pruneExpiredSlots(nowNanos: Long, pose: InterpolatedPose) {
        synchronized(trackLock) {
            pruneExpiredSlotsLocked(nowNanos, pose)
        }
    }

    private fun pruneExpiredSlotsLocked(nowNanos: Long, pose: InterpolatedPose) {
        var live = 0
        for (sl in slots) {
            if (!sl.active) continue
            // If user temporarily looked away so the locked person is outside the narrow camera FOV,
            // give a longer grace window (2.2s) so looking back immediately finds the hat still sitting on them!
            val inCamFov = isPointInCameraFov(pose.camPos, pose.camRot, sl.outX, sl.outY, sl.outZ)
            val grace = if (inCamFov) FACE_HOLD_IN_FOV_NANOS else FACE_HOLD_OFF_FOV_NANOS
            if (nowNanos - sl.lastSeenNanos > grace) {
                sl.active = false
                sl.mlTrackId = -1
            } else {
                live++
            }
        }
        activeFaceCount = live
    }

    private fun isPointInCameraFov(camPos: Vector3, camRot: Quat, wx: Float, wy: Float, wz: Float): Boolean {
        val rel = Vector3(wx - camPos.x, wy - camPos.y, wz - camPos.z)
        val invRot = Quat(-camRot.x, -camRot.y, -camRot.z, camRot.w)
        val local = rotateVec(invRot, rel)
        val d = -local.z
        if (d < 0.40f || d > 5.5f) return false
        return abs(local.x) < d * 0.72f && abs(local.y) < d * 0.56f
    }

    /**
     * Exact lerp + slerp exposure-time pose lookup AND capture-window PEAK HMD angular velocity estimator.
     * Measuring peak angular velocity across `[captureNanos - 45ms .. nowNanos]` ensures that frames exposed
     * while you were shaking your head NEVER leak delayed drift after you stop shaking!
     */
    private fun lookupInterpolatedPose(targetNanos: Long): InterpolatedPose? {
        synchronized(poseLock) {
            if (poseCount == 0) return null
            val n = poseRing.size
            val newestIdx = (poseHead + n - 1) % n
            val newest = poseRing[newestIdx]

            var peakAngVel = 0f
            var peakLinVel = 0f
            val windowFloor = targetNanos - 45_000_000L

            // Check consecutive short-interval velocities across the entire [capture-45ms .. now] span!
            var prevSample = newest
            for (k in 1 until poseCount) {
                val idx = (poseHead + n - 1 - k) % n
                val cur = poseRing[idx]
                val dtSec = (prevSample.nanos - cur.nanos) * 1e-9f
                if (dtSec >= 0.014f) {
                    val dot = abs(
                        prevSample.rot.x * cur.rot.x +
                            prevSample.rot.y * cur.rot.y +
                            prevSample.rot.z * cur.rot.z +
                            prevSample.rot.w * cur.rot.w
                    ).coerceIn(0f, 1f)
                    val av = (2f * acos(dot)) / dtSec
                    if (av > peakAngVel) peakAngVel = av
                    val lv = sqrt(
                        (prevSample.pos.x - cur.pos.x) * (prevSample.pos.x - cur.pos.x) +
                            (prevSample.pos.y - cur.pos.y) * (prevSample.pos.y - cur.pos.y) +
                            (prevSample.pos.z - cur.pos.z) * (prevSample.pos.z - cur.pos.z)
                    ) / dtSec
                    if (lv > peakLinVel) peakLinVel = lv
                    prevSample = cur
                }
                if (cur.nanos < windowFloor) break
            }

            // Bracketing samples [older, newer] around targetNanos for exact lerp + slerp
            var newerIdx = newestIdx
            var olderIdx = newestIdx
            for (k in 0 until poseCount) {
                val idx = (poseHead + n - 1 - k) % n
                val s = poseRing[idx]
                if (s.nanos >= targetNanos) {
                    newerIdx = idx
                } else {
                    olderIdx = idx
                    break
                }
            }
            val a = poseRing[olderIdx]
            val b = poseRing[newerIdx]
            val useAnchor = a.hasCamAnchor && b.hasCamAnchor
            val pa = if (useAnchor) a.camPos else a.pos
            val pb = if (useAnchor) b.camPos else b.pos
            val qa = if (useAnchor) a.camRot else a.rot
            val qb = if (useAnchor) b.camRot else b.rot

            if (targetNanos < a.nanos || targetNanos - newest.nanos > 50_000_000L ||
                b.nanos - a.nanos > 100_000_000L) return null
            val span = (b.nanos - a.nanos).toFloat()
            val t = if (span > 1e3f) ((targetNanos - a.nanos) / span).coerceIn(0f, 1f) else 1f

            val pos = Vector3(
                pa.x + (pb.x - pa.x) * t,
                pa.y + (pb.y - pa.y) * t,
                pa.z + (pb.z - pa.z) * t
            )
            val rot = slerpQuat(qa, qb, t)
            return InterpolatedPose(pos, rot, useAnchor, peakAngVel, peakLinVel)
        }
    }

    private fun mat3ToQuat(
        m00: Float, m01: Float, m02: Float,
        m10: Float, m11: Float, m12: Float,
        m20: Float, m21: Float, m22: Float
    ): Quat {
        val trace = m00 + m11 + m22
        val qx: Float; val qy: Float; val qz: Float; val qw: Float
        if (trace > 0f) {
            val s = sqrt(trace + 1f) * 2f
            qw = 0.25f * s
            qx = (m21 - m12) / s
            qy = (m02 - m20) / s
            qz = (m10 - m01) / s
        } else if (m00 > m11 && m00 > m22) {
            val s = sqrt(1f + m00 - m11 - m22) * 2f
            qw = (m21 - m12) / s
            qx = 0.25f * s
            qy = (m01 + m10) / s
            qz = (m02 + m20) / s
        } else if (m11 > m22) {
            val s = sqrt(1f + m11 - m00 - m22) * 2f
            qw = (m02 - m20) / s
            qx = (m01 + m10) / s
            qy = 0.25f * s
            qz = (m12 + m21) / s
        } else {
            val s = sqrt(1f + m22 - m00 - m11) * 2f
            qw = (m10 - m01) / s
            qx = (m02 + m20) / s
            qy = (m12 + m21) / s
            qz = 0.25f * s
        }
        return normalizeQuat(Quat(qx, qy, qz, qw))
    }

    private fun mulQuat(a: Quat, b: Quat): Quat = Quat(
        a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
        a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
        a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w,
        a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z
    )

    private fun normalizeQuat(q: Quat): Quat {
        val inv = 1f / sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w).coerceAtLeast(1e-6f)
        return Quat(q.x * inv, q.y * inv, q.z * inv, q.w * inv)
    }

    private fun slerpQuat(a: Quat, b: Quat, t: Float): Quat {
        var bx = b.x; var by = b.y; var bz = b.z; var bw = b.w
        var dot = a.x * bx + a.y * by + a.z * bz + a.w * bw
        if (dot < 0f) {
            dot = -dot; bx = -bx; by = -by; bz = -bz; bw = -bw
        }
        val qx: Float; val qy: Float; val qz: Float; val qw: Float
        if (dot > 0.9995f) {
            qx = a.x + t * (bx - a.x)
            qy = a.y + t * (by - a.y)
            qz = a.z + t * (bz - a.z)
            qw = a.w + t * (bw - a.w)
        } else {
            val theta0 = acos(dot.coerceIn(-1f, 1f))
            val sin0 = sin(theta0)
            val s0 = sin((1f - t) * theta0) / sin0
            val s1 = sin(t * theta0) / sin0
            qx = s0 * a.x + s1 * bx
            qy = s0 * a.y + s1 * by
            qz = s0 * a.z + s1 * bz
            qw = s0 * a.w + s1 * bw
        }
        return normalizeQuat(Quat(qx, qy, qz, qw))
    }

    private fun rotateVec(q: Quat, v: Vector3): Vector3 {
        val tx = 2f * (q.y * v.z - q.z * v.y)
        val ty = 2f * (q.z * v.x - q.x * v.z)
        val tz = 2f * (q.x * v.y - q.y * v.x)
        return Vector3(
            v.x + q.w * tx + (q.y * tz - q.z * ty),
            v.y + q.w * ty + (q.z * tx - q.x * tz),
            v.z + q.w * tz + (q.x * ty - q.y * tx)
        )
    }

    override fun sample(
        nowNanos: Long,
        headPos: Vector3,
        headRot: Quat,
        outTargets: Array<TrackedHead?>
    ) {
        if (usingFallback) {
            fallbackSource?.sample(nowNanos, headPos, headRot, outTargets)
            return
        }

        synchronized(poseLock) {
            val p = poseRing[poseHead]
            p.nanos = nowNanos
            p.pos = headPos
            p.rot = headRot
            p.hasCamAnchor = latestCamAnchorValid
            p.camPos = latestCamAnchorPos
            p.camRot = latestCamAnchorRot
            poseHead = (poseHead + 1) % poseRing.size
            if (poseCount < poseRing.size) poseCount++
        }

        synchronized(trackLock) {
            for (i in slots.indices) {
                val sl = slots[i]
                if (!sl.active || !sl.confirmation.ready || sl.occluded || nowNanos - sl.lastSeenNanos > FACE_HOLD_OFF_FOV_NANOS) {
                    outTargets[i] = null
                    continue
                }
                val mode = earDisplay
                val shown = if (mode == true) sl.earFollow else sl.follow
                val mix = if (mode == null) sl.profileMix else 0f
                fun adjust(a: Float, b: Float) = a + (b-a).coerceIn(-.014f,.014f) * mix
                val lead = if (sl.patchTracked || sl.pivot.pinXZ) 0f else shown.horizon(nowNanos)
                // Keep lateral latency compensation, never extrapolate noisy camera depth.
                val axis = sl.cameraAxis
                val radial = axis.x * shown.vx + axis.y * shown.vy + axis.z * shown.vz
                outTargets[i] = TrackedHead(
                    id = sl.id,
                    epoch = sl.epoch,
                    valid = true,
                    inFrame = true,
                    position = Vector3(
                        adjust(shown.x, sl.earFollow.x) + lead * (shown.vx - radial * axis.x),
                        sl.pivot.displayHeight(nowNanos),
                        adjust(shown.z, sl.earFollow.z) + lead * (shown.vz - radial * axis.z)
                    ),
                    rotation = sl.smoothRot,
                    headScale = sl.scale,
                    confidence = sl.confidence,
                    timestampNanos = sl.capture
                )
            }
        }
    }

    private fun saveDiagOverlaySnap(
        fx: Float, fy: Float, cx: Float, cy: Float,
        camPos: Vector3, camRot: Quat,
        candidates: List<DetectionCandidate>
    ) {
        runCatching {
            val bmp = detectBitmap.copy(Bitmap.Config.ARGB_8888, true)
            val canvas = Canvas(bmp)
            val invCam = Quat(-camRot.x, -camRot.y, -camRot.z, camRot.w)

            fun proj(wPt: Vector3): Pair<Float, Float>? {
                val cPt = rotateVec(invCam, Vector3(wPt.x - camPos.x, wPt.y - camPos.y, wPt.z - camPos.z))
                val d = -cPt.z
                if (d < 0.2f) return null
                return (cx + cPt.x * fx / d) to (cy - cPt.y * fy / d)
            }

            val pBrimFront = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.GREEN; strokeWidth = 4f; style = Paint.Style.STROKE }
            val pBrimBack = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.argb(120, 180, 180, 180); strokeWidth = 2f; style = Paint.Style.STROKE }
            val pCone = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.RED; strokeWidth = 3f; style = Paint.Style.STROKE }
            val pFh = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.CYAN; style = Paint.Style.FILL }
            val pTxt = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.YELLOW; textSize = 18f }

            for (c in candidates) {
                canvas.drawCircle(c.fhU, c.fhV, 5f, pFh)
            }
            synchronized(trackLock) {
                var textRow = 0
                for (sl in slots) {
                    if (!sl.active) continue
                    val hp = Vector3(sl.outX, sl.outY, sl.outZ)
                    val hr = sl.smoothRot
                    val apex = proj(Vector3(hp.x, hp.y, hp.z).let {
                        val a = rotateVec(hr, Vector3(0f, 0.28f, -0.02f))
                        Vector3(it.x + a.x, it.y + a.y, it.z + a.z)
                    })
                    var prevPt: Pair<Float, Float>? = null
                    var prevIsFront = false
                    var firstPt: Pair<Float, Float>? = null
                    var firstIsFront = false
                    for (k in 0 until 24) {
                        val ang = (2.0 * PI * k / 24.0).toFloat()
                        val localZ = sin(ang) * .114f * sl.scale
                        val isFront = localZ >= -0.01f
                        val off = rotateVec(hr, Vector3(cos(ang) * .108f * sl.scale, 0f, localZ))
                        val pt = proj(Vector3(hp.x + off.x, hp.y + off.y, hp.z + off.z))
                        if (pt != null) {
                            if (firstPt == null) { firstPt = pt; firstIsFront = isFront }
                            if (prevPt != null) {
                                canvas.drawLine(prevPt.first, prevPt.second, pt.first, pt.second, if (isFront && prevIsFront) pBrimFront else pBrimBack)
                            }
                            if (apex != null && k % 6 == 0) canvas.drawLine(pt.first, pt.second, apex.first, apex.second, pCone)
                            prevPt = pt
                            prevIsFront = isFront
                        }
                    }
                    if (prevPt != null && firstPt != null) {
                        canvas.drawLine(prevPt.first, prevPt.second, firstPt.first, firstPt.second, if (firstIsFront && prevIsFront) pBrimFront else pBrimBack)
                    }
                    val c0 = candidates.firstOrNull()
                    val yDeg = if (c0 != null) c0.camYawRad * 57.296f else 0f
                    val pDeg = if (c0 != null) c0.camPitchRad * 57.296f else 0f
                    val rDeg = if (c0 != null) c0.camRollRad * 57.296f else 0f
                    canvas.drawText(
                        "#${sl.id} d=${"%.2f".format(sl.fDepth.value)}m lock=${sl.isLocked} YPR=(${"%.0f".format(yDeg)},${"%.0f".format(pDeg)},${"%.0f".format(rDeg)})",
                        12f, 26f + textRow * 22f, pTxt
                    )
                    textRow++
                }
            }
            val dir = appContext.getExternalFilesDir(null) ?: appContext.filesDir
            val outFile = File(dir, "diag_snap.jpg")
            FileOutputStream(outFile).use { fos -> bmp.compress(Bitmap.CompressFormat.JPEG, 92, fos) }
            bmp.recycle()
            Log.i(TAG, "Saved 3D diagnostic overlay snap: ${outFile.absolutePath}")
        }.onFailure {
            Log.w(TAG, "Diag snap failed: ${it.message}")
        }
    }

    override fun close() {
        if (closed) return
        closed = true
        workerJob?.cancel()
        workerJob = null
        crowns.close()
        scope.cancel()
        fallbackSource?.close()
        fallbackSource = null
        runCatching { detector.close() }
        runCatching { detectBitmap.recycle() }
    }

    companion object {
        private const val TAG = "XmasSpace"
        private const val IMG_W = 640
        private const val IMG_H = 480
        private const val TARGET_FRAME_MS = 26L

        // Factory calibrated defaults for PICO Space Pro 640x480 rectified VST (auto-overwritten from live K)
        @Volatile private var cachedFx = 407.01f
        @Volatile private var cachedFy = 407.03f
        @Volatile private var cachedCx = 319.50f
        @Volatile private var cachedCy = 239.50f

        // 5-cue calibrated anatomical dimensions for ML Kit landmarks + factory K
        private const val ADULT_IPD_M = 0.064f
        private const val ADULT_EYE_TO_NOSE_M = 0.046f
        private const val ADULT_EYE_TO_MOUTH_M = 0.088f
        private const val ADULT_CHEEK_SPAN_M = 0.094f
        private const val ADULT_FACE_WIDTH_M = 0.168f

        // Eye midpoint to the centre of an adult hat opening, in head-local metres.
        private const val DEFAULT_FOREHEAD_OFFSET_M = .058f
        private const val SKULL_BACK_OFFSET_M = .091f

        // Physical left VST RGB camera offset relative to HMD center
        private const val PROJECTION_TRIM_X_M = .019f
        private const val FALLBACK_LEFT_CAM_X_M = -0.032f
        private const val FALLBACK_LEFT_CAM_Y_M = -0.008f

        // Conservative fallback only for unknown timestamp layouts.
        private const val EXPOSURE_LAG_NANOS = 48_000_000L

        // Capture-window HMD angular-velocity whip gate (freezes world-locked hats while YOU shake/turn head!)
        private const val HMD_STILL_RAD_S = 0.24f        // ~14 deg/s: full measurement trust
        private const val HMD_WHIP_FREEZE_RAD_S = 0.72f  // ~41 deg/s: complete world-lock via PICO 90 Hz SLAM!

        private const val FACE_HOLD_IN_FOV_NANOS = 950_000_000L
        private const val FACE_HOLD_OFF_FOV_NANOS = 2_200_000_000L
    }
}
