package com.hoyomax.xmasspace.spatial

import android.content.res.AssetManager
import android.util.Log
import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.ecs.resource.*
import com.pico.spatial.core.math.*
import java.io.DataInputStream

/** Selected B. Cache the exact moving cross sections and UVs instead of relying on
 * KHR_animation_pointer support or playing back the whole demonstration. */
internal class NoelJets {
    private val phase=intArrayOf(0,13,33,46)
    private val sheets=arrayOfNulls<TransformComponent>(4)
    private val textures=arrayOfNulls<TextureResource>(5)
    private val materials=arrayOfNulls<UnlitMaterial>(8)
    private val models=arrayOfNulls<ModelComponent>(19)
    private val frames=arrayOfNulls<MeshResource>(300)
    // Relative emission of the B core, filaments, mist and reflected light.
    private val gains=floatArrayOf(1f,.82f,.51f,.50f)
    private val streamPhase=IntArray(3)
    private val streamSize=arrayOfNulls<Vector3>(3)
    private val streamAngle=arrayOfNulls<Quat>(3)
    private val streamGain=floatArrayOf(.55f,.37f,.36f)
    private var lastBoost=-1f
    private var lastFade=-1f
    private var last=-1
    private var groundFrame=-1
    private var closed=false
    private var attached=false

    fun load(assets:AssetManager) {
        val names=arrayOf("core","veil","mist","ground","flux")
        runCatching {
            DataInputStream(assets.open("noel/jet_b.bin").buffered()).use { stream ->
                require(stream.readInt()==0x4e4a4232)
                for(layer in names.indices) {
                    textures[layer]=TextureResource.load("noel/jet_"+names[layer]+".png").apply { toGlobal() }
                    if(layer==4)for(j in 0..2) {
                        streamPhase[j]=stream.readInt().also { require(it in 0..59) }
                        streamSize[j]=Vector3(stream.readFloat(),stream.readFloat(),1f)
                        val half=stream.readFloat()*.5f
                        streamAngle[j]=Quat(kotlin.math.sin(half),0f,0f,kotlin.math.cos(half))
                    }
                    val n=stream.readInt()
                    val ground=layer==3
                    val count=stream.readInt()
                    require(n==(if(layer>=3)4 else 18) && count==(if(layer>=3)6 else 48))
                    val ids=List(count){stream.readInt().also { require(it in 0 until n) }}
                    val normals=List(n){if(ground)Vector3(0f,1f,0f) else Vector3(0f,0f,1f)}
                    val tangents=List(n){Vector4(1f,0f,0f,1f)}
                    val box=if(layer==4)BoundingBox(Vector3(.5f,0f,0f),Vector3(.51f,1.01f,.01f))
                        else if(ground)BoundingBox(Vector3.ZERO,Vector3(.75f,.01f,.75f))
                        else BoundingBox(Vector3(0f,-.25f,0f),Vector3(.36f,.36f,.36f))
                    repeat(60) { frame ->
                        val xyz=ArrayList<Vector3>(n)
                        val uv=ArrayList<Vector2>(n)
                        repeat(n) {
                            xyz.add(Vector3(stream.readFloat(),stream.readFloat(),stream.readFloat()))
                            uv.add(Vector2(stream.readFloat(),stream.readFloat()))
                        }
                        val i=60*layer+frame
                        frames[i]=MeshResource.createWithMeshModel(MeshModel(xyz,ids,normals,tangents,uv),
                            box,"NoelJetB_"+i).apply { toGlobal() }
                    }
                }
                require(stream.read()==-1)
            }
        }.onFailure { Log.e("XmasSpace","NOEL B exhaust load failed",it) }
    }

    fun attach(roots:Array<Entity?>,pads:Array<Entity?>,streams:Array<Entity?>) {
        if(closed || attached || streams.any{it==null} || pads.any{it==null} || roots.any{it==null} || frames.any{it==null})return
        // LOD 0 keeps unrelated adjacent frames out of the transparent edge.
        val sampler=MaterialTextureSampler().apply {
            sWrapMode=SamplerWrapMode.CLAMP_TO_EDGE
            tWrapMode=SamplerWrapMode.CLAMP_TO_EDGE
            minFilter=SamplerMinFilter.LINEAR
            magFilter=SamplerMagFilter.LINEAR
            lodMax=0
        }
        val faces=Array(4){ i ->
            Entity().also { sheet ->
                sheet.setName("NoelJetFace_"+i)
                sheet.components.set(TransformComponent())
                roots[i]!!.addChild(sheet)
                sheets[i]=sheet.components[TransformComponent::class.java]
            }
        }
        for(layer in 0..3) {
            val mat=ProceduralMeshes.blessingAuraMaterial(null,Color4(1f,1f,1f,1f),gains[layer])
            mat.setBaseColorTextureParameter(MaterialTextureParameter(textures[layer]!!,sampler,0))
            materials[layer]=mat
            for(i in roots.indices) {
                val model=ModelEntity(frames[layer*60+phase[i]]!!,mat)
                model.setName("NoelFlow_"+i+"_"+layer)
                val host=if(layer==3)pads[i] else faces[i]
                host!!.addChild(model)
                models[4*i+layer]=model.components[ModelComponent::class.java]
            }
        }
        // The planes stay fixed in the output frame. Only light travels along +X.
        for(j in 0..2) {
            val mat=ProceduralMeshes.blessingAuraMaterial(null,Color4(1f,1f,1f,1f),streamGain[j])
            mat.setBaseColorTextureParameter(MaterialTextureParameter(textures[4]!!,sampler,0))
            materials[4+j]=mat
            val model=ModelEntity(frames[240+streamPhase[j]]!!,mat)
            model.setName("NoelOutflow_"+j)
            val parent=streams[j]!!
            // The source shape is restored once on the child. Its authored anchor
            // remains untouched through winding, charging and delivery.
            val tr=model.components[TransformComponent::class.java] ?: TransformComponent().also { model.components.set(it) }
            tr.setScaleVector(streamSize[j]!!)
            tr.setQuaternion(streamAngle[j]!!)
            parent.addChild(model)
            models[16+j]=model.components[ModelComponent::class.java]
        }
        attached=true
    }

    // A single plane for all three strata, shared by both eyes. Rotate only
    // around the tilted nozzle axis so the tip can never point into the engine.
    fun face(i:Int,root:Entity,eye:Vector3,stage:Entity) {
        val sheet=sheets[i] ?:return
        val view=root.convertPositionFrom(eye,stage)
        if(view.x*view.x+view.z*view.z<.0001f)return
        val a=.5f*kotlin.math.atan2(view.x,view.z)
        sheet.setQuaternion(Quat(0f,kotlin.math.sin(a),0f,kotlin.math.cos(a)))
    }

    fun bindHalo(entity:Entity?) {
        if(entity==null || materials[7]!=null)return
        val comp=entity.components[ModelComponent::class.java]
        if(comp==null) {
            for(child in entity.getChildren())bindHalo(child)
            return
        }
        runCatching {
            val existing=comp.materials[0]
            val tex=when(existing) {
                is PhysicallyBasedMaterial -> existing.getEmissiveTexture() ?: existing.getBaseColorTexture()
                is UnlitMaterial -> existing.getBaseColorTexture()
                else -> null
            } ?: error("Missing aperture texture")
            val glow=ProceduralMeshes.blessingAuraMaterial(tex,Color4(1f,1f,1f,1f),.23f)
            materials[7]=glow
            comp.materials[0]=glow
        }.onFailure {
            // Avoid leaving an opaque light card over the stream on a failed texture import.
            entity.enabled=false
            Log.w("XmasSpace","NOEL halo texture unavailable",it)
        }
    }

    fun step(time:Float,fade:Float,boost:Float) {
        if(!attached)return
        if(fade!=lastFade){materials[3]?.setOpacity(fade*gains[3]);lastFade=fade}
        if(lastBoost!=boost){
            for(j in 0..2)materials[4+j]?.setOpacity(streamGain[j]*(1f+.47f*boost))
            lastBoost=boost
        }
        val tick=(time*30f).toInt()%60
        // During descent the ground plane is completely transparent.
        // Catch up from absolute time on the first visible frame, even
        // if opacity changed between two samples of the same atlas frame.
        if(fade>0f && groundFrame!=tick) {
            for(i in phase.indices)models[4*i+3]?.mesh=frames[180+(tick+phase[i])%60]!!
            groundFrame=tick
        }
        if(last==tick)return
        last=tick
        for(j in 0..2)models[16+j]?.mesh=frames[240+(tick+streamPhase[j])%60]!!
        for(i in phase.indices) {
            val f=(tick+phase[i])%60
            for(k in 0..2)models[4*i+k]?.mesh=frames[60*k+f]!!
        }
    }
    fun close() {
        if(closed)return
        closed=true
        models.fill(null)
        for(m in materials)m?.close()
        for(f in frames)f?.close()
        for(t in textures)t?.close()
    }
}
