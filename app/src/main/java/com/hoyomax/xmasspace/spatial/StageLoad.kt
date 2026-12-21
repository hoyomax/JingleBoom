package com.hoyomax.xmasspace.spatial

import android.content.Context
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.ImageBasedLightReceiverComponent
import android.os.PowerManager
import android.os.SystemClock
import android.util.Log
import com.pico.spatial.core.ecs.resource.MeshResource
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.Job
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.delay
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/**
 * Display-wake-safe, batched Stage resource loader.
 * Native resource factories execute on bounded IO workers while scene attachment
 * stays on the main thread in small batches (max 4 items) to avoid compositor stalls.
 */
@OptIn(ExperimentalCoroutinesApi::class)
internal class StageLoad(context: Context, private val scope: CoroutineScope) {
    private val power = context.getSystemService(PowerManager::class.java)
    val interactive: Boolean get() = power?.isInteractive ?: true

    private val jobs = ArrayList<() -> (() -> Unit)>()
    private val meshes = HashMap<String, MutableList<(MeshResource) -> Unit>>()
    private var collecting = true
    private var studio:Entity?=null
    private var lightPending=true
    private val pendingStudio=ArrayList<Entity>()
    fun shareLight(light:Entity){
        studio=light
        for(m in pendingStudio)lightGift(m)
        pendingStudio.clear()
    }
    fun lightGift(model:Entity){
        val source=studio
        if(source==null){if(lightPending)pendingStudio.add(model);return}
        if(model.components[ModelComponent::class.java]!=null)
            model.components.set(ImageBasedLightReceiverComponent(source))
        for(child in model.getChildren())lightGift(child)
    }
    private val workers = Dispatchers.IO.limitedParallelism(4)

    suspend fun awaitDisplay() {
        currentCoroutineContext().ensureActive()
        if (interactive) return
        Log.i(TAG, "Stage loader waiting for interactive display")
        do {
            delay(100)
        } while (!interactive)
        Log.i(TAG, "Stage display resumed")
    }

    fun <T> prepare(create: () -> T, attach: (T) -> Unit): Job? {
        if (!collecting) {
            return scope.launch {
                awaitDisplay()
                val value = withContext(workers) { create() }
                awaitDisplay()
                attach(value)
            }
        }
        jobs.add {
            val value = create()
            val bind: () -> Unit = { attach(value) }
            bind
        }
        return null
    }

    fun mesh(key: String, create: () -> MeshResource, attach: (MeshResource) -> Unit) {
        val globalCreate: () -> MeshResource = { create().apply { toGlobal() } }
        if (!collecting) {
            prepare(globalCreate, attach)
            return
        }
        val users = meshes.getOrPut(key) {
            val list = ArrayList<(MeshResource) -> Unit>()
            prepare(globalCreate) { mesh -> list.forEach { it(mesh) } }
            list
        }
        users.add(attach)
    }

    suspend fun finish(onProgress: (Float) -> Unit = {}) {
        collecting = false
        uploadBatches(jobs, ::awaitDisplay, onProgress=onProgress)
        Log.i(TAG, "Stage assets ready jobs=${jobs.size} uniqueMeshes=${meshes.size}")
        lightPending=false
        pendingStudio.clear()
        jobs.clear()
        meshes.clear()
    }

    suspend fun <T> measure(block: suspend () -> T): T = coroutineScope {
        val start = SystemClock.uptimeMillis()
        var worstDelayMs = 0L
        val pulse = launch(Dispatchers.Main.immediate) {
            while (isActive) {
                val due = SystemClock.uptimeMillis() + 50L
                delay(50L)
                worstDelayMs = maxOf(worstDelayMs, SystemClock.uptimeMillis() - due)
            }
        }
        try {
            val result = block()
            Log.i(TAG, "Stage startup elapsedMs=${SystemClock.uptimeMillis() - start} maxMainDelayMs=$worstDelayMs")
            result
        } finally {
            pulse.cancel()
        }
    }

    companion object {
        private const val TAG = "XmasSpace"
    }
}

internal suspend fun uploadBatches(
    jobs: List<() -> (() -> Unit)>,
    awaitDisplay: suspend () -> Unit,
    batchSize: Int = 4,
    onProgress: (Float) -> Unit = {}
) = coroutineScope {
    var attached = 0
    for (batch in jobs.chunked(batchSize)) {
        awaitDisplay()
        val bindings = batch.map { async(Dispatchers.IO) { it() } }.awaitAll()
        awaitDisplay()
        currentCoroutineContext().ensureActive()
        for (bind in bindings) {
            bind()
        }
        attached += batch.size
        onProgress(attached.toFloat()/jobs.size)
    }
}
