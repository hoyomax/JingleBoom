package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.ecs.BoundingBox
import com.pico.spatial.core.ecs.resource.BlendingMode
import com.pico.spatial.core.ecs.resource.MaterialCullingMode
import com.pico.spatial.core.ecs.resource.MeshModel
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.PhysicallyBasedMaterial
import com.pico.spatial.core.ecs.resource.TextureResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Vector2
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.core.math.Vector4
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * Procedural PBR geometry builders using PICO Spatial Core `MeshResource`.
 * Produces crisp starter 3D entities with zero external binary asset dependencies.
 */
internal object ProceduralMeshes {

    fun pbrMaterial(
        color: Color4,
        roughness: Float = 0.55f,
        metallic: Float = 0.0f
    ): PhysicallyBasedMaterial = PhysicallyBasedMaterial.create(BlendingMode.OPAQUE).apply {
        toGlobal()
        setDepthTest(true)
        setDepthWrite(true)
        setOpacity(1f)
        setBaseColor(color)
        setRoughness(roughness)
        setMetallic(metallic)
    }

    fun unlitMaterial(color: Color4): UnlitMaterial = UnlitMaterial.create(BlendingMode.OPAQUE).apply {
        toGlobal()
        setDepthTest(true)
        setDepthWrite(false)
        setOpacity(1f)
        setApplyToneMapping(false)
        setBaseColor(color)
    }

    fun translucentUnlitMaterial(color: Color4, opacity: Float = 0.85f): UnlitMaterial =
        UnlitMaterial.create(BlendingMode.TRANSPARENT).apply {
            toGlobal()
            setDepthTest(true)
            setDepthWrite(false)
            setOpacity(opacity)
            setApplyToneMapping(false)
            setBaseColor(color)
        }

    fun blessingSpriteMaterial(texture: TextureResource? = null, opacity: Float = 1f): UnlitMaterial =
        UnlitMaterial.create(BlendingMode.TRANSPARENT).apply {
            toGlobal()
            setDepthTest(true)
            setDepthWrite(false)
            setCullingMode(MaterialCullingMode.NONE)
            setOpacity(opacity)
            setApplyToneMapping(false)
            setBaseColor(Color4.WHITE)
            if (texture != null) setBaseColorTexture(texture)
        }

    fun blessingAuraMaterial(texture: TextureResource?, color: Color4, opacity: Float = 0.8f): UnlitMaterial =
        UnlitMaterial.create(BlendingMode.ADD).apply {
            toGlobal()
            setDepthTest(true)
            setDepthWrite(false)
            setCullingMode(MaterialCullingMode.NONE)
            setOpacity(opacity)
            setApplyToneMapping(false)
            setBaseColor(color)
            if (texture != null) setBaseColorTexture(texture)
        }

    /** Double-sided UV-mapped XY quad centered at origin facing +Z (glTF top-left UV origin). */
    fun createTexturedQuad(name: String, width: Float = 1f, height: Float = 0.5f): MeshResource =
        createTexturedQuadUv(name, width, height, 0f, 0f, 1f, 1f)

    /** Double-sided XY quad mapped to a sub-rectangle [u0..u1] x [v0..v1] (glTF top-left UV origin) for GPU flipbooks. */
    fun createTexturedQuadUv(
        name: String,
        width: Float = 1f,
        height: Float = 0.5f,
        u0: Float = 0f,
        v0: Float = 0f,
        u1: Float = 1f,
        v1: Float = 1f
    ): MeshResource {
        val hw = width * 0.5f
        val hh = height * 0.5f
        val positions = listOf(
            Vector3(-hw, -hh, 0f),
            Vector3(hw, -hh, 0f),
            Vector3(hw, hh, 0f),
            Vector3(-hw, hh, 0f)
        )
        val normals = listOf(
            Vector3(0f, 0f, 1f),
            Vector3(0f, 0f, 1f),
            Vector3(0f, 0f, 1f),
            Vector3(0f, 0f, 1f)
        )
        val tangents = listOf(
            Vector4(1f, 0f, 0f, 1f),
            Vector4(1f, 0f, 0f, 1f),
            Vector4(1f, 0f, 0f, 1f),
            Vector4(1f, 0f, 0f, 1f)
        )
        val uv0 = listOf(
            Vector2(u0, v1),
            Vector2(u1, v1),
            Vector2(u1, v0),
            Vector2(u0, v0)
        )
        val indices = listOf(0, 1, 2, 0, 2, 3)
        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals, tangents, uv0),
            BoundingBox(Vector3.ZERO, Vector3(hw, hh, 0.01f)),
            name
        )
    }

    /**
     * Double-sided flipbook tile quad mapped strictly to cell `(col, row)` of an `cols x rows`
     * baked particle-animation atlas with half-texel UV inset (zero cross-tile bilinear bleed).
     */
    fun createFlipbookTileQuad(
        name: String,
        width: Float = 1f,
        height: Float = 0.5f,
        col: Int,
        row: Int,
        cols: Int = 8,
        rows: Int = 8,
        cellW: Int = 384,
        cellH: Int = 192
    ): MeshResource {
        val hw = width * 0.5f
        val hh = height * 0.5f
        val padU = 0.5f / (cols * cellW).toFloat()
        val padV = 0.5f / (rows * cellH).toFloat()
        val u0 = (col.toFloat() / cols.toFloat()) + padU
        val u1 = ((col + 1).toFloat() / cols.toFloat()) - padU
        val v0 = (row.toFloat() / rows.toFloat()) + padV
        val v1 = ((row + 1).toFloat() / rows.toFloat()) - padV
        val positions = listOf(
            Vector3(-hw, -hh, 0f),
            Vector3(hw, -hh, 0f),
            Vector3(hw, hh, 0f),
            Vector3(-hw, hh, 0f)
        )
        val normals = listOf(
            Vector3(0f, 0f, 1f),
            Vector3(0f, 0f, 1f),
            Vector3(0f, 0f, 1f),
            Vector3(0f, 0f, 1f)
        )
        val tangents = listOf(
            Vector4(1f, 0f, 0f, 1f),
            Vector4(1f, 0f, 0f, 1f),
            Vector4(1f, 0f, 0f, 1f),
            Vector4(1f, 0f, 0f, 1f)
        )
        val uv0 = listOf(
            Vector2(u0, v1),
            Vector2(u1, v1),
            Vector2(u1, v0),
            Vector2(u0, v0)
        )
        val indices = listOf(0, 1, 2, 0, 2, 3)
        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals, tangents, uv0),
            BoundingBox(Vector3.ZERO, Vector3(hw, hh, 0.01f)),
            name
        )
    }

    /** Plump low-poly glowing candy-orb / fairy bubble mesh for cute Q-elastic particle clouds. */
    fun createCuteOrb(name: String, radius: Float = 0.016f, stacks: Int = 5, slices: Int = 8): MeshResource {
        val positions = ArrayList<Vector3>()
        val normals = ArrayList<Vector3>()
        val indices = ArrayList<Int>()
        for (i in 0..stacks) {
            val phi = (PI * i / stacks).toFloat()
            val sp = sin(phi)
            val cp = cos(phi)
            for (j in 0..slices) {
                val theta = (2.0 * PI * j / slices).toFloat()
                val nx = sp * cos(theta)
                val ny = cp
                val nz = sp * sin(theta)
                positions.add(Vector3(nx * radius, ny * radius, nz * radius))
                normals.add(Vector3(nx, ny, nz))
            }
        }
        val stride = slices + 1
        for (i in 0 until stacks) {
            for (j in 0 until slices) {
                val a = i * stride + j
                val b = a + 1
                val c = (i + 1) * stride + j
                val d = c + 1
                if (i > 0) {
                    indices.add(a); indices.add(b); indices.add(c)
                }
                if (i < stacks - 1) {
                    indices.add(b); indices.add(d); indices.add(c)
                }
            }
        }
        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals),
            BoundingBox(Vector3.ZERO, Vector3(radius, radius, radius)),
            name
        )
    }

    fun snowPbrMaterial(
        color: Color4,
        opacity: Float = 1f,
        translucent: Boolean = false,
        baseColorTex: TextureResource? = null,
        normalTex: TextureResource? = null,
        roughnessTex: TextureResource? = null,
        normalScale: Float = 1.15f
    ): PhysicallyBasedMaterial =
        PhysicallyBasedMaterial.create(if (translucent) BlendingMode.FADE else BlendingMode.OPAQUE).apply {
            toGlobal()
            setDepthTest(true)
            setDepthWrite(!translucent)
            setOpacity(opacity)
            setBaseColor(color)
            setRoughness(0.84f)
            setMetallic(0.02f)
            if (baseColorTex != null) setBaseColorTexture(baseColorTex)
            if (normalTex != null) {
                setNormalTexture(normalTex)
                setNormalScale(normalScale)
            }
            if (roughnessTex != null) setRoughnessTexture(roughnessTex)
        }

    /** Delicate 6-point winter frost crystal star for Disney & Aurora Helix magic VFX. */
    fun createSixPointCrystal(name: String, outerRadius: Float = 0.040f, innerRadius: Float = 0.011f): MeshResource {
        val positions = ArrayList<Vector3>()
        val normals = ArrayList<Vector3>()
        val indices = ArrayList<Int>()
        fun addTri(a: Vector3, b: Vector3, c: Vector3) {
            val ux = b.x - a.x; val uy = b.y - a.y; val uz = b.z - a.z
            val vx = c.x - a.x; val vy = c.y - a.y; val vz = c.z - a.z
            var nx = uy * vz - uz * vy
            var ny = uz * vx - ux * vz
            var nz = ux * vy - uy * vx
            val len = sqrt(nx * nx + ny * ny + nz * nz).coerceAtLeast(1e-6f)
            nx /= len; ny /= len; nz /= len
            val n = Vector3(nx, ny, nz)
            val base = positions.size
            positions.add(a); normals.add(n)
            positions.add(b); normals.add(n)
            positions.add(c); normals.add(n)
            indices.add(base); indices.add(base + 1); indices.add(base + 2)
        }
        val ringCount = 12
        val frontApex = Vector3(0f, 0f, innerRadius * 0.72f)
        val backApex = Vector3(0f, 0f, -innerRadius * 0.72f)
        val ring = Array(ringCount) { i ->
            val angle = (PI * 0.5 + 2.0 * PI * i / ringCount).toFloat()
            val r = if (i % 2 == 0) outerRadius else innerRadius
            Vector3(r * cos(angle), r * sin(angle), 0f)
        }
        for (i in 0 until ringCount) {
            val curr = ring[i]
            val next = ring[(i + 1) % ringCount]
            addTri(frontApex, curr, next)
            addTri(backApex, next, curr)
        }
        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals),
            BoundingBox(Vector3.ZERO, Vector3(outerRadius, outerRadius, innerRadius)),
            name
        )
    }

    /**
     * Hand-packed organic snowball / fractured snow clump mesh (inspired by `Snowball_V3` `hull()`).
     * Uses verified counter-clockwise OUTWARD winding, smooth seam-stitched vertex normals,
     * equirectangular UVs, and analytic tangents for full PBR snow normal/roughness mapping.
     */
    fun createSnowballClump(
        name: String,
        radius: Float = 0.049f,
        roughAmp: Float = 0.085f,
        stacks: Int = 32,
        slices: Int = 48
    ): MeshResource {
        val stride = slices + 1
        val vertCount = (stacks + 1) * stride
        val positions = ArrayList<Vector3>(vertCount)
        val tangents = ArrayList<Vector4>(vertCount)
        val uv0 = ArrayList<Vector2>(vertCount)
        val nxAcc = FloatArray(vertCount)
        val nyAcc = FloatArray(vertCount)
        val nzAcc = FloatArray(vertCount)

        // Multi-frequency 3D hand-packed snow crust (smooth spherical silhouette when roughAmp is subtle!)
        fun bump(nx: Float, ny: Float, nz: Float): Float {
            val b1 = sin(nx * 3.7f + ny * 2.9f + 0.6f) * cos(nz * 3.4f - ny * 2.1f)
            val b2 = sin(nx * 7.8f - nz * 6.9f + ny * 5.4f) * 0.48f
            val b3 = cos(nx * 14.2f + ny * 12.6f - nz * 11.8f) * 0.20f
            val dentScale = if (roughAmp >= 0.06f) 1f else 0f
            val dxT = nx + 0.34f; val dyT = ny - 0.14f; val dzT = nz - 0.89f
            val thumb = -0.055f * dentScale * (1f - (dxT * dxT * 3.2f + dyT * dyT * 4.0f + dzT * dzT * 3.2f)).coerceIn(0f, 1f)
            val dxP = nx - 0.42f; val dyP = ny + 0.22f; val dzP = nz + 0.84f
            val palm = -0.045f * dentScale * (1f - (dxP * dxP * 2.4f + dyP * dyP * 2.8f + dzP * dzP * 2.4f)).coerceIn(0f, 1f)
            return radius * (1f + roughAmp * (b1 * 0.56f + b2 * 0.30f + b3 * 0.14f) + thumb + palm)
        }

        for (i in 0..stacks) {
            val v = i.toFloat() / stacks.toFloat()
            val phi = (PI * v).toFloat()
            val sp = sin(phi)
            val cp = cos(phi)
            for (j in 0..slices) {
                val u = j.toFloat() / slices.toFloat()
                // Force j == slices to exact angle 0 so meridian seam vertices match bit-for-bit
                val theta = if (j == slices) 0f else (2.0 * PI * u).toFloat()
                val ct = cos(theta)
                val st = sin(theta)
                val sx = sp * ct
                val sy = cp
                val sz = sp * st
                val r = bump(sx, sy, sz)
                positions.add(Vector3(sx * r, sy * r, sz * r))
                // Tangent along +u (+theta): (-sin(theta), 0, cos(theta)), bitangent N x T points +v (-Y) -> w = +1
                tangents.add(Vector4(-st, 0f, ct, 1f))
                uv0.add(Vector2(u, v))
            }
        }

        val indices = ArrayList<Int>(stacks * slices * 6)
        fun addOutwardTri(ia: Int, ib: Int, ic: Int) {
            val a = positions[ia]
            val b = positions[ib]
            val c = positions[ic]
            val ux = b.x - a.x; val uy = b.y - a.y; val uz = b.z - a.z
            val vx = c.x - a.x; val vy = c.y - a.y; val vz = c.z - a.z
            val fnx = uy * vz - uz * vy
            val fny = uz * vx - ux * vz
            val fnz = ux * vy - uy * vx
            nxAcc[ia] += fnx; nyAcc[ia] += fny; nzAcc[ia] += fnz
            nxAcc[ib] += fnx; nyAcc[ib] += fny; nzAcc[ib] += fnz
            nxAcc[ic] += fnx; nyAcc[ic] += fny; nzAcc[ic] += fnz
            indices.add(ia); indices.add(ib); indices.add(ic)
        }

        // Verified CCW outward winding: (b-a) moves +theta (+Z at +X), (c-a) moves +phi (-Y) => (b-a)x(c-a) = +X (OUTWARD!)
        for (i in 0 until stacks) {
            for (j in 0 until slices) {
                val a = i * stride + j
                val b = a + 1
                val c = (i + 1) * stride + j
                val d = c + 1
                if (i > 0) addOutwardTri(a, b, c)
                if (i < stacks - 1) addOutwardTri(b, d, c)
            }
        }

        // Stitch seam normals across j = 0 and j = slices so there is zero lighting seam
        for (i in 0..stacks) {
            val i0 = i * stride
            val i1 = i0 + slices
            val sx = nxAcc[i0] + nxAcc[i1]
            val sy = nyAcc[i0] + nyAcc[i1]
            val sz = nzAcc[i0] + nzAcc[i1]
            nxAcc[i0] = sx; nyAcc[i0] = sy; nzAcc[i0] = sz
            nxAcc[i1] = sx; nyAcc[i1] = sy; nzAcc[i1] = sz
        }

        val normals = ArrayList<Vector3>(vertCount)
        for (k in 0 until vertCount) {
            val len = sqrt(nxAcc[k] * nxAcc[k] + nyAcc[k] * nyAcc[k] + nzAcc[k] * nzAcc[k])
            if (len > 1e-6f) {
                normals.add(Vector3(nxAcc[k] / len, nyAcc[k] / len, nzAcc[k] / len))
            } else {
                val p = positions[k]
                val plen = sqrt(p.x * p.x + p.y * p.y + p.z * p.z).coerceAtLeast(1e-6f)
                normals.add(Vector3(p.x / plen, p.y / plen, p.z / plen))
            }
        }

        val bound = radius * (1f + roughAmp + 0.1f)
        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals, tangents, uv0),
            BoundingBox(Vector3.ZERO, Vector3(bound, bound, bound)),
            name
        )
    }

    /** Crisp 3D Disney-style 4-point cartoon sparkle star centered at the origin. */
    fun createFourPointStar(name: String, outerRadius: Float = 0.045f, innerRadius: Float = 0.011f): MeshResource {
        val positions = ArrayList<Vector3>()
        val normals = ArrayList<Vector3>()
        val indices = ArrayList<Int>()

        fun addTri(a: Vector3, b: Vector3, c: Vector3) {
            val ux = b.x - a.x; val uy = b.y - a.y; val uz = b.z - a.z
            val vx = c.x - a.x; val vy = c.y - a.y; val vz = c.z - a.z
            var nx = uy * vz - uz * vy
            var ny = uz * vx - ux * vz
            var nz = ux * vy - uy * vx
            val len = sqrt(nx * nx + ny * ny + nz * nz).coerceAtLeast(1e-6f)
            nx /= len; ny /= len; nz /= len
            val n = Vector3(nx, ny, nz)
            val base = positions.size
            positions.add(a); normals.add(n)
            positions.add(b); normals.add(n)
            positions.add(c); normals.add(n)
            indices.add(base); indices.add(base + 1); indices.add(base + 2)
        }

        val ringCount = 8
        val frontApex = Vector3(0f, 0f, innerRadius * 0.95f)
        val backApex = Vector3(0f, 0f, -innerRadius * 0.95f)
        val ring = Array(ringCount) { i ->
            val angle = (PI * 0.5 + 2.0 * PI * i / ringCount).toFloat()
            val r = if (i % 2 == 0) outerRadius else innerRadius
            Vector3(r * cos(angle), r * sin(angle), 0f)
        }
        for (i in 0 until ringCount) {
            val curr = ring[i]
            val next = ring[(i + 1) % ringCount]
            addTri(frontApex, curr, next)
            addTri(backApex, next, curr)
        }
        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals),
            BoundingBox(Vector3.ZERO, Vector3(outerRadius, outerRadius, innerRadius)),
            name
        )
    }

    /** Flat-shaded upright cone centered at Y in [0, height]. */
    fun createCone(name: String, radius: Float, height: Float, segments: Int = 18): MeshResource {
        val positions = ArrayList<Vector3>(segments * 6)
        val normals = ArrayList<Vector3>(segments * 6)
        val indices = ArrayList<Int>(segments * 6)

        val slopeLen = sqrt(radius * radius + height * height)
        val ny = radius / slopeLen
        val nr = height / slopeLen
        val apex = Vector3(0f, height, 0f)
        val baseCenter = Vector3(0f, 0f, 0f)

        for (i in 0 until segments) {
            val a0 = (2.0 * PI * i / segments).toFloat()
            val a1 = (2.0 * PI * ((i + 1) % segments) / segments).toFloat()
            val am = 0.5f * (a0 + a1)

            val p0 = Vector3(radius * cos(a0), 0f, radius * sin(a0))
            val p1 = Vector3(radius * cos(a1), 0f, radius * sin(a1))
            val sideNormal = Vector3(nr * cos(am), ny, nr * sin(am))

            // Side face (counter-clockwise outward winding)
            val baseIdx = positions.size
            positions.add(apex); normals.add(sideNormal)
            positions.add(p1); normals.add(sideNormal)
            positions.add(p0); normals.add(sideNormal)
            indices.add(baseIdx); indices.add(baseIdx + 1); indices.add(baseIdx + 2)

            // Base cap
            val capIdx = positions.size
            val down = Vector3(0f, -1f, 0f)
            positions.add(baseCenter); normals.add(down)
            positions.add(p0); normals.add(down)
            positions.add(p1); normals.add(down)
            indices.add(capIdx); indices.add(capIdx + 1); indices.add(capIdx + 2)
        }

        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals),
            BoundingBox(Vector3(0f, height * 0.5f, 0f), Vector3(radius, height * 0.5f, radius)),
            name
        )
    }

    /** Upright cylinder centered at Y in [0, height]. */
    fun createCylinder(name: String, radius: Float, height: Float, segments: Int = 16): MeshResource {
        val positions = ArrayList<Vector3>(segments * 12)
        val normals = ArrayList<Vector3>(segments * 12)
        val indices = ArrayList<Int>(segments * 12)

        for (i in 0 until segments) {
            val a0 = (2.0 * PI * i / segments).toFloat()
            val a1 = (2.0 * PI * ((i + 1) % segments) / segments).toFloat()
            val c0 = cos(a0); val s0 = sin(a0)
            val c1 = cos(a1); val s1 = sin(a1)

            val b0 = Vector3(radius * c0, 0f, radius * s0)
            val b1 = Vector3(radius * c1, 0f, radius * s1)
            val t0 = Vector3(radius * c0, height, radius * s0)
            val t1 = Vector3(radius * c1, height, radius * s1)
            val n0 = Vector3(c0, 0f, s0)
            val n1 = Vector3(c1, 0f, s1)

            val idx = positions.size
            positions.add(b0); normals.add(n0)
            positions.add(t0); normals.add(n0)
            positions.add(t1); normals.add(n1)
            positions.add(b1); normals.add(n1)
            indices.add(idx); indices.add(idx + 1); indices.add(idx + 2)
            indices.add(idx); indices.add(idx + 2); indices.add(idx + 3)
        }

        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals),
            BoundingBox(Vector3(0f, height * 0.5f, 0f), Vector3(radius, height * 0.5f, radius)),
            name
        )
    }

    /** Faceted 8-point Christmas crystal star centered at the origin. */
    fun createCrystalStar(name: String, outerRadius: Float = 0.11f, innerRadius: Float = 0.045f): MeshResource {
        val positions = ArrayList<Vector3>()
        val normals = ArrayList<Vector3>()
        val indices = ArrayList<Int>()

        fun addTri(a: Vector3, b: Vector3, c: Vector3) {
            val ux = b.x - a.x; val uy = b.y - a.y; val uz = b.z - a.z
            val vx = c.x - a.x; val vy = c.y - a.y; val vz = c.z - a.z
            var nx = uy * vz - uz * vy
            var ny = uz * vx - ux * vz
            var nz = ux * vy - uy * vx
            val len = sqrt(nx * nx + ny * ny + nz * nz).coerceAtLeast(1e-6f)
            nx /= len; ny /= len; nz /= len
            val n = Vector3(nx, ny, nz)
            val base = positions.size
            positions.add(a); normals.add(n)
            positions.add(b); normals.add(n)
            positions.add(c); normals.add(n)
            indices.add(base); indices.add(base + 1); indices.add(base + 2)
        }

        val points = 5
        val ringCount = points * 2
        val frontApex = Vector3(0f, 0f, innerRadius * 0.9f)
        val backApex = Vector3(0f, 0f, -innerRadius * 0.9f)
        val ring = Array(ringCount) { i ->
            val angle = (PI * 0.5 + 2.0 * PI * i / ringCount).toFloat()
            val r = if (i % 2 == 0) outerRadius else innerRadius
            Vector3(r * cos(angle), r * sin(angle), 0f)
        }

        for (i in 0 until ringCount) {
            val curr = ring[i]
            val next = ring[(i + 1) % ringCount]
            addTri(frontApex, curr, next)
            addTri(backApex, next, curr)
        }

        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals),
            BoundingBox(Vector3.ZERO, Vector3(outerRadius, outerRadius, innerRadius)),
            name
        )
    }

    /** Thin horizontal floor halo ring centered at Y = 0.01f. */
    fun createFloorRing(name: String, innerRadius: Float, outerRadius: Float, segments: Int = 48): MeshResource {
        val positions = ArrayList<Vector3>(segments * 4)
        val normals = ArrayList<Vector3>(segments * 4)
        val indices = ArrayList<Int>(segments * 6)
        val up = Vector3(0f, 1f, 0f)
        val y = 0.01f

        for (i in 0 until segments) {
            val a0 = (2.0 * PI * i / segments).toFloat()
            val a1 = (2.0 * PI * ((i + 1) % segments) / segments).toFloat()
            val pIn0 = Vector3(innerRadius * cos(a0), y, innerRadius * sin(a0))
            val pOut0 = Vector3(outerRadius * cos(a0), y, outerRadius * sin(a0))
            val pOut1 = Vector3(outerRadius * cos(a1), y, outerRadius * sin(a1))
            val pIn1 = Vector3(innerRadius * cos(a1), y, innerRadius * sin(a1))

            val idx = positions.size
            positions.add(pIn0); normals.add(up)
            positions.add(pOut0); normals.add(up)
            positions.add(pOut1); normals.add(up)
            positions.add(pIn1); normals.add(up)
            indices.add(idx); indices.add(idx + 2); indices.add(idx + 1)
            indices.add(idx); indices.add(idx + 3); indices.add(idx + 2)
        }

        return MeshResource.createWithMeshModel(
            MeshModel(positions, indices, normals),
            BoundingBox(Vector3(0f, y, 0f), Vector3(outerRadius, 0.02f, outerRadius)),
            name
        )
    }
}
