package com.hoyomax.xmasspace.spatial

import android.util.Log
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.sense.base.AnchorUpdate
import com.pico.spatial.sense.base.SemanticLabelType
import com.pico.spatial.sense.mesh.MeshTrackingManager
import com.pico.spatial.sense.plane.PlaneOrientation
import com.pico.spatial.sense.plane.PlaneTrackingManager
import java.util.concurrent.ConcurrentHashMap
import kotlin.math.abs

/**
 * Subscribes to PICO room planes & optional 3D scene mesh anchors:
 * 1. Measures true room floor height for snow debris fade and tray placement.
 * 2. Caches pre-transformed Stage-space triangles so eye-gaze rays can hit and shatter
 *    snowballs directly on real-world MR walls, tables, furniture, and scanned targets!
 */
internal class RoomPlanes {
    private class CachedSurface(
        val minX: Float, val minY: Float, val minZ: Float,
        val maxX: Float, val maxY: Float, val maxZ: Float,
        // Packed triangles: [ax,ay,az, bx,by,bz, cx,cy,cz, ...]
        val tris: FloatArray
    )

    private val pending = ConcurrentHashMap<Long, () -> Unit>()
    private val surfaces = HashMap<Long, CachedSurface>()
    private var cancelPlanes: (() -> Unit)? = null
    private var cancelMesh: (() -> Unit)? = null
    var floorDetected: Boolean = false
        private set

    private fun transformPoint(pos: Vector3, rot: Quat, local: Vector3): Vector3 {
        val qx = rot.x; val qy = rot.y; val qz = rot.z; val qw = rot.w
        val tx = 2f * (qy * local.z - qz * local.y)
        val ty = 2f * (qz * local.x - qx * local.z)
        val tz = 2f * (qx * local.y - qy * local.x)
        return Vector3(
            pos.x + local.x + qw * tx + (qy * tz - qz * ty),
            pos.y + local.y + qw * ty + (qz * tx - qx * tz),
            pos.z + local.z + qw * tz + (qx * ty - qy * tx)
        )
    }

    private fun buildSurface(
        root: Entity,
        anchorPos: Vector3,
        anchorRot: Quat,
        vertices: List<Vector3>,
        indices: List<Int>
    ): CachedSurface? {
        val triCount = indices.size / 3
        if (triCount <= 0 || vertices.isEmpty()) return null
        val worldVerts = Array(vertices.size) { idx ->
            root.convertPositionFrom(transformPoint(anchorPos, anchorRot, vertices[idx]), null)
        }
        var minX = Float.POSITIVE_INFINITY; var minY = Float.POSITIVE_INFINITY; var minZ = Float.POSITIVE_INFINITY
        var maxX = Float.NEGATIVE_INFINITY; var maxY = Float.NEGATIVE_INFINITY; var maxZ = Float.NEGATIVE_INFINITY
        for (v in worldVerts) {
            if (!v.x.isFinite() || !v.y.isFinite() || !v.z.isFinite()) return null
            if (v.x < minX) minX = v.x; if (v.x > maxX) maxX = v.x
            if (v.y < minY) minY = v.y; if (v.y > maxY) maxY = v.y
            if (v.z < minZ) minZ = v.z; if (v.z > maxZ) maxZ = v.z
        }
        // Cap per-anchor triangles cleanly so raycast stays <0.05 ms on XR2+
        val step = if (triCount > 400) (triCount / 400).coerceAtLeast(1) else 1
        val outCount = (triCount + step - 1) / step
        val tris = FloatArray(outCount * 9)
        var out = 0
        var t = 0
        while (t < triCount && out + 8 < tris.size) {
            val ia = indices[t * 3]
            val ib = indices[t * 3 + 1]
            val ic = indices[t * 3 + 2]
            if (ia in worldVerts.indices && ib in worldVerts.indices && ic in worldVerts.indices) {
                val a = worldVerts[ia]; val b = worldVerts[ib]; val c = worldVerts[ic]
                tris[out++] = a.x; tris[out++] = a.y; tris[out++] = a.z
                tris[out++] = b.x; tris[out++] = b.y; tris[out++] = b.z
                tris[out++] = c.x; tris[out++] = c.y; tris[out++] = c.z
            }
            t += step
        }
        if (out == 0) return null
        val trimmed = if (out == tris.size) tris else tris.copyOf(out)
        return CachedSurface(minX - 0.03f, minY - 0.03f, minZ - 0.03f, maxX + 0.03f, maxY + 0.03f, maxZ + 0.03f, trimmed)
    }

    fun start(root: Entity, onFloorHeight: (Float) -> Unit) {
        try {
            val sub = PlaneTrackingManager.subscribeAnchorUpdate { update ->
                val anchor = update.anchor
                val uuid = anchor.anchorUUID
                val key = uuid.mostSignificantBits xor uuid.leastSignificantBits
                if (update.event == AnchorUpdate.Event.REMOVED) {
                    pending[key] = { surfaces.remove(key) }
                } else {
                    val tr = anchor.transform
                    val origin = tr.position
                    val rot = tr.quaternion
                    val verts = anchor.vertices
                    val idxs = anchor.indices
                    val isFloor = anchor.planeOrientation == PlaneOrientation.HORIZONTAL_UPWARD &&
                        anchor.semantics == SemanticLabelType.FLOOR
                    pending[key] = {
                        if (isFloor) {
                            val height = root.convertPositionFrom(origin, null).y
                            if (height.isFinite()) {
                                onFloorHeight(height)
                                if (!floorDetected) {
                                    floorDetected = true
                                    Log.i(TAG, "Measured room floor Y=$height")
                                }
                            }
                        }
                        val surf = buildSurface(root, origin, rot, verts, idxs)
                        if (surf != null) surfaces[key] = surf else surfaces.remove(key)
                    }
                }
            }
            cancelPlanes = { sub.cancel() }
            PlaneTrackingManager.start()
            Log.i(TAG, "Room plane tracking started")
        } catch (e: Exception) {
            Log.w(TAG, "Room plane tracking unavailable, using stage floor fallback: ${e.javaClass.simpleName}")
        }

        // Also subscribe to 3D room Scene Mesh if available so snowballs hit & shatter on real objects/walls
        try {
            val meshSub = MeshTrackingManager.subscribeAnchorUpdate { update ->
                val anchor = update.anchor
                val uuid = anchor.anchorUUID
                val key = (uuid.mostSignificantBits xor uuid.leastSignificantBits) xor 0x5EEDBEEFL
                if (update.event == AnchorUpdate.Event.REMOVED) {
                    pending[key] = { surfaces.remove(key) }
                } else {
                    val tr = anchor.transform
                    val origin = tr.position
                    val rot = tr.quaternion
                    val verts = anchor.vertices
                    val idxs = anchor.indices
                    pending[key] = {
                        val surf = buildSurface(root, origin, rot, verts, idxs)
                        if (surf != null) surfaces[key] = surf else surfaces.remove(key)
                    }
                }
            }
            cancelMesh = { meshSub.cancel() }
            MeshTrackingManager.start()
            Log.i(TAG, "Room 3D scene mesh tracking started")
        } catch (e: Exception) {
            Log.i(TAG, "Room 3D mesh tracking unavailable: ${e.javaClass.simpleName}")
        }
    }

    fun update() {
        if (pending.isEmpty()) return
        repeat(4) {
            val iterator = pending.keys.iterator()
            if (!iterator.hasNext()) return
            pending.remove(iterator.next())?.invoke()
        }
    }

    /**
     * Zero-allocation raycast along eye-gaze ray against real-world MR planes & 3D scene meshes.
     * Returns hit distance in meters in [minDist, maxDist], or Float.NaN if no real surface hit.
     */
    fun raycast(
        ox: Float, oy: Float, oz: Float,
        dx: Float, dy: Float, dz: Float,
        minDist: Float = 0.45f,
        maxDist: Float = 7.50f
    ): Float {
        if (surfaces.isEmpty()) return Float.NaN
        var bestT = maxDist
        var hit = false
        val invDx = if (abs(dx) > 1e-6f) 1f / dx else 1e9f
        val invDy = if (abs(dy) > 1e-6f) 1f / dy else 1e9f
        val invDz = if (abs(dz) > 1e-6f) 1f / dz else 1e9f

        for (s in surfaces.values) {
            // Fast slab AABB reject
            val tx1 = (s.minX - ox) * invDx; val tx2 = (s.maxX - ox) * invDx
            val ty1 = (s.minY - oy) * invDy; val ty2 = (s.maxY - oy) * invDy
            val tz1 = (s.minZ - oz) * invDz; val tz2 = (s.maxZ - oz) * invDz
            val tmin = maxOf(minOf(tx1, tx2), minOf(ty1, ty2), minOf(tz1, tz2))
            val tmax = minOf(maxOf(tx1, tx2), maxOf(ty1, ty2), maxOf(tz1, tz2))
            if (tmax < minDist || tmin > bestT || tmin > tmax) continue

            val tris = s.tris
            var i = 0
            while (i + 8 < tris.size) {
                val ax = tris[i]; val ay = tris[i + 1]; val az = tris[i + 2]
                val e1x = tris[i + 3] - ax; val e1y = tris[i + 4] - ay; val e1z = tris[i + 5] - az
                val e2x = tris[i + 6] - ax; val e2y = tris[i + 7] - ay; val e2z = tris[i + 8] - az
                i += 9

                // Moller-Trumbore ray-triangle intersection (double-sided)
                val hx = dy * e2z - dz * e2y
                val hy = dz * e2x - dx * e2z
                val hz = dx * e2y - dy * e2x
                val a = e1x * hx + e1y * hy + e1z * hz
                if (abs(a) < 1e-6f) continue
                val f = 1f / a
                val sx = ox - ax; val sy = oy - ay; val sz = oz - az
                val u = f * (sx * hx + sy * hy + sz * hz)
                if (u < 0f || u > 1f) continue
                val qx = sy * e1z - sz * e1y
                val qy = sz * e1x - sx * e1z
                val qz = sx * e1y - sy * e1x
                val v = f * (dx * qx + dy * qy + dz * qz)
                if (v < 0f || u + v > 1f) continue
                val t = f * (e2x * qx + e2y * qy + e2z * qz)
                if (t >= minDist && t < bestT) {
                    bestT = t
                    hit = true
                }
            }
        }
        return if (hit) bestT else Float.NaN
    }

    fun stop() {
        if (cancelPlanes != null) {
            runCatching { cancelPlanes?.invoke() }
            runCatching { PlaneTrackingManager.stop() }
        }
        if (cancelMesh != null) {
            runCatching { cancelMesh?.invoke() }
            runCatching { MeshTrackingManager.stop() }
        }
        cancelPlanes = null
        cancelMesh = null
        pending.clear()
        surfaces.clear()
    }

    companion object {
        private const val TAG = "XmasSpace"
    }
}
