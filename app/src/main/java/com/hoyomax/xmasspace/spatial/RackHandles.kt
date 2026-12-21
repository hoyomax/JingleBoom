package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.core.math.Quat
import kotlin.math.*

/** World-space shifts are independent of the original stage anchor and of each other. */
internal class RackPlacement {
    val rows=Array(2){GiftPose()}
    val knob=Array(2){GiftPose()}
    private val shift=Array(2){GiftPose()}
    private val start=GiftPose()
    var moving=-1; private set
    fun refresh(base:GiftPose, reset:Boolean=false){
        if(reset)moving=-1
        for(i in 0..1){
            val o=shift[i]
            if(reset)o.set(0f,0f,0f)
            rows[i].set(base.x+o.x,base.y+o.y,base.z+o.z,0f,base.qy,0f,base.qw)
            knob[i].set(-.118f,if(i==0).031f else -.226f,-.360f)
            knob[i].parent(rows[i])
        }
    }
    fun begin(p:GiftPose):Int {
        var best=.042f*.042f
        for(i in 0..1){
            val q=knob[i]
            val x=p.x-q.x;val y=max(0f,abs(p.y-q.y)-.035f);val z=p.z-q.z
            val d=x*x+y*y+z*z
            if(d<best){best=d;moving=i}
        }
        if(moving>=0){
            val o=shift[moving]
            start.set(p.x-o.x,p.y-o.y,p.z-o.z)
        }
        return moving
    }
    fun step(p:GiftPose,hold:Boolean){
        if(moving<0)return
        if(!hold){moving=-1;return}
        val o=shift[moving]
        o.set(p.x-start.x,p.y-start.y,p.z-start.z)
    }
}

/** A pinch aims through the midpoint between the LEFT thumb and index.
 * No eye direction or right hand is involved. Prefer the smallest angular miss. */
internal object AirPick {
    fun score(eye:GiftPose,p:GiftPose,item:GiftPose,radius:Float):Float {
        val x=p.x-eye.x; val y=p.y-eye.y; val z=p.z-eye.z
        val dx=item.x-p.x;val dy=item.y-p.y;val dz=item.z-p.z
        val n=sqrt(x*x+y*y+z*z)
        val d2=dx*dx+dy*dy+dz*dz
        if(n<.115f || radius<.012f || d2>(.63f+radius)*(.63f+radius))return Float.MAX_VALUE
        val depth=(x*dx+y*dy+z*dz)/n
        if(depth<-.035f)return Float.MAX_VALUE
        val radial=sqrt(max(0f,d2-depth*depth))
        val tol=radius*.81f+.026f+.062f*depth
        if(radial>tol)return Float.MAX_VALUE
        return radial/(n+depth)+.065f*max(depth,0f)
    }
    fun swipeRow(rows:Array<GiftPose>,hand:GiftPose,eye:GiftPose):Int{
        var k=-1;var best=Float.MAX_VALUE
        for(i in 0..1){
            val r=rows[i]
            val c=1-2*r.qy*r.qy;val s=2*r.qy*r.qw
            val x=hand.x-r.x;val z=hand.z-r.z
            val hx=x*c-z*s; val hz=z*c+x*s
            val ex=(eye.x-r.x)*c-(eye.z-r.z)*s
            val ez=(eye.z-r.z)*c+(eye.x-r.x)*s
            val projection=if(ez-hz>.09f)((ez+.43f)/(ez-hz)).coerceIn(.65f,3.5f) else 1f
            val px=ex+(hx-ex)*projection
            val dy=eye.y+(hand.y-eye.y)*projection-r.y-(if(i==0).043f else -.226f)
            val nearY=hand.y-r.y-(if(i==0).043f else -.226f)
            val miss=min(abs(dy),abs(nearY)+.035f)
            if(hz in -.74f.. .25f && (px in -.72f..-.058f || hx in -.62f..-.065f)
                && miss<.152f && miss<best) {best=miss;k=i}
        }
        return k
    }
    // Short shiver, accelerated transfer, single soft seating kick.
    fun travel(age:Float):Float {
        val x=((age-.103f)/.171f).coerceIn(0f,1f)
        return x*x*(3f-2f*x)
    }
}

internal class RackHandles(private val stage:Entity){
    private val roots=Array(2){Entity()}
    private val transforms=Array(2){TransformComponent()}
    private var closed=false
    fun load(load:StageLoad){
        for(i in 0..1){
            val root=roots[i]
            root.setName(if(i==0)"hat_handle" else "prop_handle")
            root.components.set(transforms[i])
            transforms[i]=root.components[TransformComponent::class.java]?:transforms[i]
            root.enabled=false
            stage.addChild(root)
        }
        load.mesh("rack_grip", {ProceduralMeshes.createCylinder("rack_grip",.01f,.01f,20)}){mesh->
            if(!closed)for(i in 0..1){
                val gold=ProceduralMeshes.pbrMaterial(Color4(1f,.57f,.115f,1f),.24f,.66f)
                val enamel=ProceduralMeshes.pbrMaterial(if(i==0)Color4(.018f,.45f,.23f,1f)
                        else Color4(.82f,.024f,.04f,1f),.22f,.12f)
                fun band(y:Float,height:Float,r:Float,trim:Boolean){
                    val e=ModelEntity(mesh,if(trim)gold else enamel)
                    e.components.set(TransformComponent().apply{
                        setScaleVector(Vector3(r*100f,height*100f,r*100f))
                        setPosition(Vector3(0f,y,0f))
                    })
                    roots[i].addChild(e)
                    load.lightGift(e)
                }
                band(-.037f,.074f,.014f,false)
                for(sign in intArrayOf(-1,1)){
                    band(.037f*sign-.0045f,.009f,.018f,true)
                    band(.025f*sign-.0013f,.0026f,.0148f,true)
                }
            }
        }
    }
    fun draw(p:RackPlacement){
        for(i in 0..1){
            val a=p.knob[i];val size=if(p.moving==i)1.16f else 1f
            transforms[i].setPosition(Vector3(a.x,a.y,a.z))
            transforms[i].setQuaternion(Quat(a.qx,a.qy,a.qz,a.qw))
            transforms[i].setScaleVector(Vector3(size,size,size))
            if(!roots[i].selfEnabled)roots[i].enabled=true
        }
    }
    fun close(){closed=true;for(root in roots)root.destroy()}
}
