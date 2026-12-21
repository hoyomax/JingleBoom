package com.hoyomax.xmasspace.spatial

import android.util.Log
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.SkeletonPoseComponent
import com.pico.spatial.core.math.Transform

/** One instance per loaded style. All accesses stay on the Stage main thread. */
internal class HatSkeletonBinding(
    private val slot: Int,
    private val style: Int,
    private val model: Entity,
    private val onMesh: (Entity) -> Unit
) {
    class Ready(
        val component: SkeletonPoseComponent,
        val restTransforms: List<Transform>,
        val jointToCanonical: IntArray
    ) {
        val workingTransforms: MutableList<Transform> = ArrayList(restTransforms)
    }

    private var ready: Ready? = null
    private var mesh: Entity? = null
    private var attempts = 0
    private var waitFrames = 0
    private var firstWrite = true
    private val label = "Hat[$slot] style $style"

    private fun pending(reason: String): Ready? {
        // Quick startup retries. Keep checking at low frequency if the mesh is streamed later.
        waitFrames = when {
            attempts < 8 -> 0
            attempts < 24 -> 4
            else -> 44
        }
        if (attempts == 1 || attempts == 8 || attempts == 24 || attempts % 120 == 0) {
            Log.w(TAG, "$label bind pending attempt=$attempts $reason")
        }
        return null
    }

    /** Called for the visible, enabled style after selecting it. Never cache a zero-joint result. */
    fun prepare(): Ready? {
        ready?.let { return it }
        if (waitFrames > 0) {
            waitFrames--
            return null
        }
        attempts++
        return try {
            if (!model.selfEnabled || model.scene == null) return pending("model inactive")
            val target = model.findSkinnedMeshEntity().firstOrNull()
                ?: return pending("mesh missing")
            if (target !== mesh) {
                onMesh(target)
                mesh = target
            }
            val pose = target.components[SkeletonPoseComponent::class.java]
            if (pose == null) {
                // Read the installed component on a later frame, not the new detached wrapper.
                target.components.set(SkeletonPoseComponent())
                return pending("component requested")
            }
            val count = pose.getJointCount()
            if (count <= 0) return pending("component present count=$count")
            val names = pose.getJointNames()
            val initial = pose.getJointTransforms()
            if (names.size != count || initial.size != count) {
                return pending("count=$count names=${names.size} rest=${initial.size}")
            }
            val map = IntArray(count) { j ->
                val name = names[j].substringAfterLast('/').substringAfterLast('|').substringAfterLast(':')
                SimFrame.BONE_NAMES.indexOf(name)
            }
            // Unknown helper joints pass through at rest. Missing/ambiguous driven joints are unsafe.
            if (SimFrame.BONE_NAMES.indices.any { id -> map.count { it == id } != 1 }) {
                return pending("incomplete joint map names=$names")
            }
            val binding = Ready(pose, initial.toList(), map)
            ready = binding
            firstWrite = true
            Log.i(TAG, "$label bound: $count joints mapped=${SimFrame.BONE_COUNT} attempts=$attempts")
            attempts = 0
            binding
        } catch (e: RuntimeException) {
            pending("SDK ${e.javaClass.simpleName} ${e.message}")
        }
    }

    /** Never issue a pose on a hidden or replaced style. Called from PostSystemUpdate only. */
    fun flush() {
        val state = ready ?: return
        if (!model.selfEnabled) return
        val accepted = try {
            state.component.setJointTransforms(state.workingTransforms)
        } catch (e: RuntimeException) {
            false
        }
        if (accepted) {
            if (firstWrite) Log.i(TAG, "$label first pose accepted joints=${state.workingTransforms.size}")
            firstWrite = false
        } else {
            // Do not take the previously animated transforms as a new rest pose after a
            // transient write failure. Re-discover only if the underlying component changed.
            if (firstWrite || attempts == 0) Log.w(TAG, "$label pose write rejected")
            firstWrite = false
            attempts++
            if (attempts == 1 || attempts % 45 == 0) {
                val current = model.findSkinnedMeshEntity().firstOrNull()
                if (current !== mesh || current?.components?.get(SkeletonPoseComponent::class.java) !== state.component) {
                    ready = null
                    waitFrames = 1
                }
            }
        }
    }

    private companion object {
        const val TAG = "XmasSpace"
    }
}
