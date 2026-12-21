package com.hoyomax.xmasspace.spatial

import android.util.Log
import com.pico.spatial.core.ecs.BoundingBox
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.resource.*
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Vector3
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Shared stage streams. The indexed flight batch replaces both plain streams during solo flight. */
internal class VolumeSurface(private val data: VolumeBuffer, private val glow: Boolean,
                             private val texturePath: String = "volume04/flight.png",
                             private val name: String = if (data.atlas) "volume04_flight"
                                 else if (glow) "volume04_bloom" else "volume04_prisms",
                             cones: Boolean = false, private val translucent:Boolean=false) {
    private var atlas: TextureResource? = null
    val ready get() = !closed && !failed && model!=null
    private val plan=FxMeshPlan(data,cones)
    private val meshes=arrayOfNulls<MeshResource>(plan.triangles.size)
    private var component:ModelComponent?=null
    private var bound=-1
    private var model: ModelEntity? = null
    private var shader: UnlitMaterial? = null
    private var visible = false
    private var closed = false
    private var failed = false
    private var fixed=false
    private inner class StreamWriter(private val tier:Int):RawMeshBufferWriter {
        override fun write(buffer: ByteBuffer): Boolean {
            if(buffer.capacity()<plan.words(tier)*4)return false
            buffer.clear()
            plan.write(tier,buffer.order(ByteOrder.nativeOrder()).asIntBuffer())
            return true
        }
    }
    private val writers=Array(plan.triangles.size){StreamWriter(it)}

    private fun create(tier:Int): MeshResource {
        val stride=plan.stride
        val vertices=plan.words(tier)/stride
        val n=plan.triangles[tier]*3
        val label=if(tier==plan.full)name else name+"_"+plan.triangles[tier]
        val indices = object : RawMeshBufferWriter {
            override fun write(buffer: ByteBuffer): Boolean {
                buffer.order(ByteOrder.nativeOrder())
                for(i in 0 until n)buffer.putShort(i*2,plan.index(i).toShort())
                return true
            }
        }
        return RawMeshDescriptorBuilder().use { builder ->
            builder.streamLayout(RawMeshStreamLayout(0,0,stride*4))
                .streamAttribute(RawMeshStreamAttribute(MeshVertexAttribute.POSITION,MeshVertexAttributeType.FLOAT3,false,0,0))
                .streamAttribute(RawMeshStreamAttribute(MeshVertexAttribute.COLOR,MeshVertexAttributeType.UBYTE4,true,12,0))
            if(data.atlas) builder.streamAttribute(RawMeshStreamAttribute(
                MeshVertexAttribute.UV0,MeshVertexAttributeType.FLOAT2,false,16,0))
            builder.vertexCount(vertices).indexCount(n).indexType(MeshIndexSizeType.UNSIGNED_SHORT)
                .isDynamic(true).boundingBox(BoundingBox(Vector3.ZERO,Vector3(48f,32f,48f)))
                .addSubMesh(0,n,0,label,PrimitiveType.TRIANGLES)
                .build().use { descriptor ->
                    RawMesh.create(descriptor).use { raw ->
                        check(raw.populateVertexBuffer(0,writers[tier]))
                        check(raw.populateIndicesBuffer(indices))
                        MeshResource.createWithRawMesh(raw,label).apply { toGlobal() }
                    }
                }
        }
    }

    fun attach(root: Entity, load: StageLoad) {
        load.prepare(create = {
            runCatching {
                val pool=arrayOfNulls<MeshResource>(meshes.size)
                pool[plan.full]=create(plan.full)
                try {
                    for(tier in 0 until plan.full) {
                        pool[tier]=runCatching { create(tier) }.onFailure {
                            Log.w("XmasSpace","Optional FX buffer $name/$tier unavailable",it)
                        }.getOrNull()
                    }
                    val tex=if(data.atlas) TextureResource.load(texturePath).apply { toGlobal() } else null
                    pool to tex
                } catch(e:Throwable) { pool.forEach{it?.close()};throw e }
            }.onFailure { Log.e("XmasSpace","Volume04 $name init",it) }.getOrNull()
        }, attach = { resource ->
            if (resource!=null) {
                val (pool,texture)=resource
                if (closed) { pool.forEach{it?.close()}; texture?.close() } else {
                    pool.copyInto(meshes)
                    bound=plan.full
                    val raw=checkNotNull(meshes[bound])
                    atlas = texture
                    val mode=when {
                        translucent -> BlendingMode.TRANSPARENT
                        glow -> BlendingMode.ADD
                        else -> BlendingMode.OPAQUE
                    }
                    val mat = UnlitMaterial.create(mode).apply {
                        toGlobal()
                        setDepthTest(true)
                        setDepthWrite(!glow && !translucent)
                        setApplyToneMapping(false)
                        setOpacity(if(translucent).59f else 1f)
                        setBaseColor(Color4.WHITE)
                        if (texture!=null) setBaseColorTexture(texture)
                        setCullingMode(MaterialCullingMode.NONE)
                    }
                    shader = mat
                    model = ModelEntity(raw,mat).also {
                        it.setName(name)
                        it.enabled = false
                        root.addChild(it)
                        component=it.components[ModelComponent::class.java]
                        fixed=component==null
                    }
                }
            }
        })
    }

    private fun upload(tier:Int):Boolean {
        return try { uploadBuffer(tier) } catch(e:RuntimeException) {
            Log.w("XmasSpace","FX stream $name tier=$tier",e)
            false
        }
    }

    private fun uploadBuffer(tier:Int):Boolean {
        val m=meshes[tier] ?:return false
        if(!m.updateRawMeshVertexBuffer(0,writers[tier]))return false
        // Publish the new mesh only after its data has been fully written.
        // All sizes share a single model and the same shader and texture.
        if(bound!=tier) {
            val renderer=component ?:return false
            renderer.mesh=m
            bound=tier
        }
        return true
    }

    fun submit() {
        if(model==null)return
        if(data.used==0 || failed){hide();return}
        plan.prepare()
        var tier=if(fixed)plan.full else plan.choose()
        while(tier<plan.full && meshes[tier]==null)tier++
        if(!upload(tier)) {
            if(!fixed && tier!=plan.full)Log.w("XmasSpace","FX stream $name using full capacity")
            fixed=true
            if(tier==plan.full || !upload(plan.full)) {
                Log.e("XmasSpace","Volume04 GPU stream rejected: $name")
                failed=true
                hide()
                return
            }
        }
        if (!visible) {
            model?.enabled = true
            visible = true
        }
    }

    fun hide() {
        plan.idle()
        if (visible) model?.enabled = false
        visible = false
    }

    fun close() {
        closed = true
        model = null
        component=null
        for(i in meshes.indices){meshes[i]?.close();meshes[i]=null}
        shader?.close()
        shader = null
        atlas?.close()
        atlas = null
    }
}
