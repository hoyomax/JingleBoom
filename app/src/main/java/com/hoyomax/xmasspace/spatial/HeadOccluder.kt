package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.ecs.BoundingBox
import com.pico.spatial.core.ecs.resource.MeshModel
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.math.Vector3
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

/** Rigid depth proxy relative to the tracked hat seat (+Z towards the nose).
 * Keep temple coverage narrower at the brim than at the ears and cheeks.
 * The jaw can extend forwards without cutting a notch out of the front brim. */
internal object HeadOccluder {
    private class Ring(val y: Float, val width: Float, val depth: Float, val z: Float)
    private val rings = arrayOf(
        Ring( .065f, .000f, .000f, .003f),
        Ring( .059f, .033f, .039f, .003f),
        Ring( .044f, .056f, .065f, .005f),
        Ring( .023f, .071f, .082f, .007f),
        Ring( .000f, .080f, .092f, .010f),
        Ring(-.025f, .085f, .100f, .015f),
        Ring(-.047f, .092f, .108f, .020f),
        Ring(-.067f, .100f, .116f, .022f),
        Ring(-.092f, .104f, .119f, .024f),
        Ring(-.117f, .101f, .116f, .028f),
        Ring(-.144f, .092f, .105f, .034f),
        Ring(-.171f, .078f, .083f, .045f),
        Ring(-.192f, .058f, .060f, .054f),
        Ring(-.206f, .032f, .034f, .059f),
        Ring(-.212f, .000f, .000f, .061f)
    )
    private const val SIDES = 40

    fun mesh(name: String, lining:Boolean=false): MeshResource {
        val positions = ArrayList<Vector3>(SIDES * rings.size)
        val normals = ArrayList<Vector3>(SIDES * rings.size)
        val indices = ArrayList<Int>()
        for ((i,r) in rings.withIndex()) {
            val phi = (PI * i / rings.lastIndex).toFloat()
            for (j in 0 until SIDES) {
                val theta = (2.0 * PI * j / SIDES).toFloat()
                val x = cos(theta)
                val z = sin(theta)
                // Keep the front liner inside recessed eyes and mouths while
                // shielding the back of the skull behind a thin clock face.
                val depth=when {
                    !lining -> r.depth
                    z<0f -> r.depth*(1f+HeadCover.LINER_REAR)
                    else -> r.depth*HeadCover.LINER_FACE
                }
                val jaw=if(lining) (-.144f-r.y).coerceAtLeast(0f)*HeadCover.LINER_JAW else 0f
                positions.add(Vector3(r.width*x, r.y, r.z+depth*z+jaw))
                normals.add(Vector3(sin(phi)*x,cos(phi),sin(phi)*z))
                if (i == rings.lastIndex) continue
                val a = i * SIDES + j
                val b = i * SIDES + (j+1) % SIDES
                if (i > 0) {
                    indices.add(a); indices.add(b); indices.add(a+SIDES)
                }
                if (i < rings.lastIndex-1) {
                    indices.add(b); indices.add(b+SIDES); indices.add(a+SIDES)
                }
            }
        }
        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals),
            BoundingBox(Vector3(0f,-.074f,.024f),Vector3(.11f,.15f,if(lining).19f else .13f)), name
        )
    }
}
