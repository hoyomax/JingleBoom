package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.hand.HandJoint
import com.pico.spatial.tracking.hand.HandPose
import kotlin.math.*

/** Recording build only. The same 26 stage joints drive input and this
 * translucent overlay. It has no colliders and never feeds the simulator. */
internal class LoaderGlove(private val stage:Entity,private val side:String) {
    private val root=Entity().apply{setName("HandPreview_"+side);enabled=false}
    private val parts=arrayOfNulls<TransformComponent>(25)
    private val points=Array(26){Vector3(0f,0f,0f)}
    private val order=DrawOrderGroup.create()
    private val indices=HandJoint.Index.entries
    private val tint=if(side=="Left")Color4(.39f,.90f,1f,1f) else Color4(1f,.73f,.49f,1f)
    private val skin=ProceduralMeshes.translucentUnlitMaterial(tint,.30f)
    private val hand=ProceduralMeshes.translucentUnlitMaterial(tint,.17f)
    private val fingertips=ProceduralMeshes.translucentUnlitMaterial(tint,.46f)
    private var closed=false
    val ready get()=parts.last()!=null
    fun load(loader:StageLoad){
        stage.addChild(root)
        for(m in listOf(skin,hand,fingertips)) {m.setDepthTest(false);m.setDepthWrite(false)}
        loader.mesh("PreviewHandJoint", {ProceduralMeshes.createCuteOrb("PreviewHandJoint",.01f,7,12)}) { mesh ->
            if(!closed)for(i in parts.indices){
                val e=ModelEntity(mesh,when(i){9,12,15,18,21->fingertips;in 7..21->skin;else->hand})
                e.setName("Joint"+side+"_"+i)
                e.components.set(SortAsUIElementComponent(2f))
                e.components.set(DrawOrderGroupComponent(order,i+3))
                e.components.set(TransformComponent())
                root.addChild(e)
                parts[i]=e.components[TransformComponent::class.java]
            }
        }
    }
    private fun piece(i:Int,a:Vector3,b:Vector3,r:Float,pad:Float=.006f) {
        val x=b.x-a.x;val y=b.y-a.y;val z=b.z-a.z
        val len=sqrt(x*x+y*y+z*z).coerceAtLeast(1e-6f)
        val inv=1f/len
        val k=sqrt((2f+2f*z*inv).coerceAtLeast(0f))
        val tr=parts[i]?:return
        tr.setPosition(Vector3(a.x+.5f*x,a.y+.5f*y,a.z+.5f*z))
        tr.setQuaternion(if(k<.0001f) Quat(1f,0f,0f,0f) else Quat(-y*inv/k,x*inv/k,0f,k*.5f))
        tr.setScaleVector(Vector3(r*100f,r*100f,(len*.5f+pad)*100f))
    }
    fun update(hand:HandPose?,show:Boolean){
        if(!show || !ready || hand==null){root.enabled=false;return}
        for(j in points.indices){
            val p=stage.convertPositionFrom(hand[indices[j]].position,null)
            if(!p.x.isFinite() || !p.y.isFinite() || !p.z.isFinite()) {root.enabled=false;return}
            points[j]=p
        }
        val wrist=points[1];val middle=points[12]
        fun cuffPoint(v:Float)=Vector3(wrist.x+(middle.x-wrist.x)*v,
            wrist.y+(middle.y-wrist.y)*v,wrist.z+(middle.z-wrist.z)*v)
        piece(0,cuffPoint(-.68f),wrist,.030f,.01f)
        piece(1,wrist,points[0],.026f,.014f)
        piece(2,points[2],points[7],.015f,.009f)
        for(j in 0..3)piece(3+j,points[6+j*5],points[7+j*5],.014f,.012f)
        var i=7
        for(j in 2..4)piece(i++,points[j],points[j+1],.0138f-(j-2)*.0018f,.008f)
        for(j in 7..22 step 5)for(k in 0..2)piece(i++,points[j+k],points[j+k+1],
            .011f-.00115f*k-(if(j==22).0014f else 0f),.007f)
        piece(22,points[0],points[3],.017f,.01f)
        piece(23,points[7],points[17],.016f,.009f)
        piece(24,points[17],points[22],.015f,.009f)
        root.enabled=true
    }
    fun close(){closed=true;root.destroy();skin.close();hand.close();fingertips.close()}
}
