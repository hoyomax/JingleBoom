package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.TextureResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.*
import kotlin.math.*

/** SM_Festoon is a child of the animated telescope. Local lamp centres from the GLB. */
internal class BarrelLights {
    private val data=floatArrayOf(
        -.143828f,-.103319f,-.005941f,3f, -.137273f,-.090674f,-.050094f,1f,
        -.134625f,-.060080f,-.084066f,2f, -.144298f,-.017339f,-.101751f,0f,
        -.134512f,.028346f,-.099433f,3f, -.136931f,.068376f,-.077371f,2f,
        -.144070f,.095050f,-.039592f,1f, -.132850f,.103138f,.005923f,0f,
        -.139796f,.090674f,.050094f,1f, -.142065f,.059921f,.084253f,2f,
        -.139746f,-.068935f,.077272f,2f, -.132638f,-.095378f,.039601f,0f)
    private val colors=arrayOf(Color4(.12f,.71f,1f,1f),Color4(1f,.09f,.025f,1f),
        Color4(1f,.62f,.1f,1f),Color4(.12f,1f,.36f,1f))
    private val mats=ArrayList<UnlitMaterial>()
    private val tr=ArrayList<TransformComponent>()
    private var sprite:TextureResource?=null
    private var frame:Entity?=null
    private var last=-1
    private var priorBurst=false
    private var closed=false
    fun load(loader:StageLoad){
        loader.prepare(create={runCatching{TextureResource.load("deer_bloom.png").apply{toGlobal()}}.getOrNull()},
            attach={t -> if(closed)t?.close() else {sprite=t;attach()}})
    }
    fun bind(model:Entity){
        frame=model.findEntity("SM_Festoon") ?: model.findEntity("CTRL_Telescope")
        attach()
    }
    private fun attach(){
        val texture=sprite ?: return
        val root=frame ?: return
        if(closed||tr.isNotEmpty())return
        val quad=ProceduralMeshes.createTexturedQuad("bore_light",2f,2f)
        for(i in 0..11){
            val k=4*i
            val mat=ProceduralMeshes.blessingAuraMaterial(texture,colors[data[k+3].toInt()],.3f)
            val e=ModelEntity(quad,mat)
            val x=TransformComponent()
            x.setPosition(Vector3(data[k],data[k+1]*1.045f,data[k+2]*1.045f))
            x.setScaleVector(Vector3(.031f,.031f,.031f))
            e.components.set(x)
            root.addChild(e)
            mats.add(mat)
            tr.add(e.components[TransformComponent::class.java]?:x)
        }
    }
    fun update(stage:Entity,eye:Vector3,t:Float,action:Float){
        val root=frame ?: return
        val tick=(t*30).toInt()
        if(last==tick || tr.isEmpty())return
        val prior=last;last=tick
        val v=root.convertPositionFrom(eye,stage)
        val len=sqrt(v.x*v.x+v.y*v.y+v.z*v.z)
        val w=len+v.z
        val n=sqrt(v.x*v.x+v.y*v.y+w*w)
        val q=if(n<1e-6f)Quat(0f,1f,0f,0f)else Quat(-v.y/n,v.x/n,0f,w/n)
        val step=tick/54
        // Colour changes happen at the pulse trough. Short warm flash on discharge.
        val envelope=.5f-.5f*cos(6.2831853f*(tick%54)/54f)
        val burst=action in 131f..148f
        for(i in tr.indices) {
            tr[i].setQuaternion(q)
            val a=.5f+.5f*cos(6.2831853f*(t/1.8f-i/6f))
            mats[i].setOpacity(if(burst).96f else .095f+envelope*(.24f+.65f*a*a))
            if(prior<0 || step!=prior/54 || priorBurst!=burst)
                mats[i].setBaseColor(colors[if(burst)2 else (data[4*i+3].toInt()+step)%4])
        }
        priorBurst=burst
    }
    fun close(){closed=true;sprite?.close();sprite=null;tr.clear();mats.clear()}
}
