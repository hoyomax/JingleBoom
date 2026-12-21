package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.ecs.resource.*
import com.pico.spatial.core.math.*
import kotlin.math.*

/** The soft guide fades at the midpoint of the launch ray. Aiming still uses its full range. */
internal class LaserSight(private val stage: Entity) {
    val aim = LaserAim()
    private var beam: Entity? = null
    private var tr: TransformComponent? = null
    private var material: UnlitMaterial? = null
    private var bloom: TextureResource? = null
    private var closed = false
    private var intensity=-1f

    fun load(loader: StageLoad) {
        loader.prepare(create = {
            val texture = TextureResource.load("deer_bloom.png").apply { toGlobal() }
            val mesh = lightVolume().apply { toGlobal() }
            texture to mesh
        }, attach = { (texture, mesh) ->
            if (closed) {
                texture.close()
                mesh.close()
            } else {
                bloom = texture
                val m = ProceduralMeshes.blessingAuraMaterial(texture, Color4(1f,.022f,.034f,1f), .24f)
                material = m
                val e = ModelEntity(mesh, m)
                e.setName("GiftSight")
                e.enabled = false
                e.components.set(TransformComponent())
                stage.addChild(e)
                tr = e.components[TransformComponent::class.java]
                beam = e
            }
        })
    }

    // Concentric shells share a single additive material and draw call. The radial
    // lookup supplies both the soft edge and the fade along each tapered shell.
    private fun lightVolume(): MeshResource {
        val pos = ArrayList<Vector3>()
        val normal = ArrayList<Vector3>()
        val uv = ArrayList<Vector2>()
        val indices = ArrayList<Int>()
        val sides = 10
        val shells = floatArrayOf(.57f,1.14f,1.95f,3.12f,4.58f,6.25f)
        val offsets = floatArrayOf(0f,.056f,.112f,.172f,.236f,.313f)
        for (layer in shells.indices) for (j in 0..10) {
            val t = j*.1f
            val radius = shells[layer]*taper(t)
            val base = pos.size
            val v = .5f + .488f*t*t
            for (i in 0 until sides) {
                val a = (2*PI*i/sides).toFloat()
                val x = cos(a); val z = sin(a)
                pos.add(Vector3(x*radius,t,z*radius))
                normal.add(Vector3(x,0f,z))
                uv.add(Vector2(.5f+offsets[layer],v))
                if (j>0) {
                    val p = base+i; val q = base+(i+1)%sides
                    indices.addAll(listOf(p-sides,p,q,q,q-sides,p-sides))
                }
            }
        }
        val tangent = normal.map { Vector4(-it.z,0f,it.x,1f) }
        return MeshResource.createWithMeshModel(MeshModel(pos,indices,normal,tangent,uv),
            BoundingBox(Vector3(0f,.5f,0f),Vector3(6.3f,.5f,6.3f)), "GiftBeamSoft")
    }

    fun hide() {
        aim.clear()
        beam?.let { if (it.selfEnabled) it.enabled=false }
    }

    fun track(input:FloatArray,lip:GiftPose,item:CatalogueItem,pinned:Boolean,room:RoomPlanes?) {
        if(!aim.solve(input,lip,item,pinned,room)) { hide(); return }
        // Keep the short soft red beam. Brighten on a head lock. A dim beam still supports free fire.
        val light=if(item==CatalogueItem.SNOWBALL).24f else if(aim.target>=0).42f else .15f
        if(light!=intensity) {material?.setOpacity(light);intensity=light}
    }

    fun draw() {
        val t = tr ?: return
        if (!aim.active) return
        val width = min(.0034f,.00154f+.00039f*aim.range)
        t.setPosition(Vector3(aim.x,aim.y,aim.z))
        t.setQuaternion(beamRotation(aim.dx,aim.dy,aim.dz))
        t.setScaleVector(Vector3(width,visibleLength(aim.range),width))
        beam?.let { if (!it.selfEnabled) it.enabled=true }
    }

    fun close() {
        closed=true
        beam?.removeFromParent()
        beam?.destroy()
        material?.close()
        bloom?.close()
        beam=null
        tr=null
    }

    companion object {
        fun visibleLength(range:Float) = .5f*range
        fun taper(t:Float) = 1f-.84f*t
        fun beamRotation(x:Float,y:Float,z:Float):Quat {
            val w=1f+y
            val n=sqrt(z*z+x*x+w*w)
            return if(n<1e-6f) Quat(1f,0f,0f,0f) else Quat(z/n,0f,-x/n,w/n)
        }
    }
}
