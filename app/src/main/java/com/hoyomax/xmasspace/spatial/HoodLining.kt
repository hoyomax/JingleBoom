package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Vector3

/** A solid, matte lining behind the authored shell. The ordinary depth-only
 * face proxy would punch a passthrough hole in the mask, notably under the
 * chin and through the clear ice. Both eyes render this same 3D surface. */
internal class HoodLining(private val stage:Entity) {
    private class Liner(val root:ModelEntity,val tr:TransformComponent,
                        val paint:com.pico.spatial.core.ecs.resource.PhysicallyBasedMaterial) {
        var tone=-1
    }
    private val liners=arrayOfNulls<Liner>(SimFrame.HAT_COUNT)
    private var closed=false

    fun attach(load:StageLoad) {
        load.mesh("full_head_liner",{HeadOccluder.mesh("full_head_liner",lining=true)}) { mesh ->
            if(!closed) for(i in liners.indices) {
                val paint=ProceduralMeshes.pbrMaterial(Color4(.12f,.05f,.03f,1f),.83f)
                val root=ModelEntity(mesh,paint)
                root.setName("hood_liner_$i")
                root.enabled=false
                val tr=TransformComponent()
                root.components.set(tr)
                stage.addChild(root)
                load.lightGift(root)
                liners[i]=Liner(root,root.components[TransformComponent::class.java] ?: tr,paint)
            }
        }
    }

    fun step(out:FloatArray,targets:Array<TrackedHead?>,hats:Array<SantaHatRig>,propMask:Int) {
        for(i in liners.indices) {
            val liner=liners[i] ?: continue
            val b=SimFrame.hatBase(i)
            val cover=HeadCover.read(out,i)
            val target=targets.getOrNull(out[b+2].toInt())
            val drawn=if(SimFrame.hoodProp(out,i)>0) propMask and (1 shl i)!=0 else hats[i].root.selfEnabled
            if(cover==null || !drawn || out[b+1]<.5f || out[b].toInt()!=SimFrame.HAT_WORN ||
                target==null || !target.valid || !target.inFrame) {
                if(liner.root.selfEnabled)liner.root.enabled=false
                continue
            }
            val color=cover.lining
            if(liner.tone!=color) {
                fun channel(shift:Int):Float { val v=((color ushr shift) and 255)/255f; return v*v }
                liner.paint.setBaseColor(Color4(channel(16),channel(8),channel(0),1f))
                liner.tone=color
            }
            val sc=target.headScale
            val d=rotateWinter(target.rotation,Vector3(0f,
                HeadCover.wearY(HeadCover.LINER_DY)*sc,HeadCover.wearZ(HeadCover.LINER_DZ)*sc))
            val p=target.position
            liner.tr.setPosition(Vector3(p.x+d.x,p.y+d.y,p.z+d.z))
            liner.tr.setQuaternion(target.rotation)
            val size=sc*HeadCover.WEAR_SCALE
            liner.tr.setScaleVector(Vector3(HeadCover.LINER_X*size,HeadCover.LINER_Y*size,HeadCover.LINER_Z*size))
            if(!liner.root.selfEnabled)liner.root.enabled=true
        }
    }

    fun close() {
        closed=true
        for(l in liners)l?.root?.destroy()
        liners.fill(null)
    }
}
