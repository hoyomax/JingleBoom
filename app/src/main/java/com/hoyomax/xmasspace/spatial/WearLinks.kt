package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import kotlin.math.*

/** Logical wearer slots survive changes in the detector's temporary IDs.
 * No photos, biometric embeddings or cross-session data. Inputs and memory
 * are stage-space poses. Reserve a slot while its actor is worn or flying. */
internal class WearLinks {
    private class Slot {
        var pose:TrackedHead?=null
        var face=-1
        var epoch=0
        var updated=0L
        var observed=0L
        var match:TrackedHead?=null
        var reserved=false
        var hadFace=false
        var sourceChanged=0L
    }
    private val slots=Array(SimFrame.MAX_TARGETS){Slot()}
    private val used=BooleanArray(slots.size)
    private val candidate=arrayOfNulls<TrackedHead>(slots.size)
    private fun key(t:TrackedHead)=t.epoch*8+t.id
    private fun metric(a:Vector3,b:Vector3):Float{
        val x=a.x-b.x;val y=a.y-b.y;val z=a.z-b.z
        return sqrt(x*x+2.25f*y*y+z*z)
    }
    // Face and silhouette have different monocular depth estimates. Suppress
    // duplicates in angular coordinates as well as depth-aware 3D space.
    private fun overlaps(a:Vector3,b:Vector3,eye:Vector3):Boolean {
        val x=a.x-eye.x;val y=a.y-eye.y;val z=a.z-eye.z
        val l=b.x-eye.x;val m=b.y-eye.y;val n=b.z-eye.z
        val h=x*x+y*y+z*z
        val d=(x*l+y*m+z*n)/max(.01f,h)
        if(d !in .57f..1.68f)return false
        val dx=x*d-l;val dy=y*d-m;val dz=z*d-n
        val radius=.145f+.04f*sqrt(h)
        return dx*dx+dy*dy+dz*dz<radius*radius
    }
    fun route(now:Long,eye:Vector3,view:Quat,raw:Array<TrackedHead?>,boxes:List<TrackedHead>,out:FloatArray?) {
        for(s in slots){s.reserved=false;s.match=null}
        if(out!=null)for(i in 0 until SimFrame.HAT_COUNT){
            val j=SimFrame.hatBase(i)
            val k=out[j+2].toInt()
            if(k in slots.indices && (out[j].toInt()==SimFrame.HAT_WORN ||
                    out[j].toInt()==SimFrame.HAT_FLYING))slots[k].reserved=true
        }
        var n=0
        for(t in raw)if(t!=null && t.valid && t.inFrame)candidate[n++]=t
        val faces=n
        for(t in boxes){
            if(n==slots.size)break
            if(now-t.timestampNanos !in 0L..640_000_000L ||
                !HeadVisibilityGate.isInCameraFov(eye,view,t.position))continue
            var duplicate=false
            for(i in 0 until faces)if(overlaps(t.position,candidate[i]!!.position,eye)){
                duplicate=true;break
            }
            if(!duplicate)candidate[n++]=t
        }
        raw.fill(null);used.fill(false)
        fun assign(s:Slot,i:Int){s.match=candidate[i];used[i]=true}
        for(s in slots){
            val a=s.pose ?: continue
            if(!s.reserved && now-s.observed>1_400_000_000L){
                s.pose=null;s.face=-1;continue
            }
            // A surviving ML track outranks a spatially nearer stranger.
            for(i in 0 until faces){
                val b=candidate[i]!!
                if(!used[i] && key(b)==s.face && metric(a.position,b.position)<.69f){
                    assign(s,i);break
                }
            }
        }
        // Nearest unambiguous match only. Never attach a dormant hat to a
        // random new person just because a detector index became free.
        for(pass in 0..1)for(i in 0 until n){
            if(used[i])continue
            val b=candidate[i]!!
            if((pass==0)!=(!b.outline))continue
            var best:Slot?=null;var score=10f;var next=10f
            for(s in slots){
                val a=s.pose ?: continue
                if(s.match!=null || b.timestampNanos<s.observed-65_000_000L)continue
                val gap=(now-s.observed)*1e-9f
                val limit=if(gap>3f).34f else min(.72f,.28f+1.35f*gap)
                var d=metric(a.position,b.position)
                if(a.outline!=b.outline && overlaps(a.position,b.position,eye))d*=.54f
                if(d>limit || abs(a.position.y-b.position.y)>.26f)continue
                if(d<score){next=score;score=d;best=s}else next=min(next,d)
            }
            if(best!=null && next-score>.072f){
                var nearer=false
                for(j in 0 until n)if(j!=i && !used[j] && candidate[j]!!.outline==b.outline &&
                    metric(best.pose!!.position,candidate[j]!!.position)<score+.035f)nearer=true
                if(!nearer)assign(best,i)
            }
        }
        for(i in 0 until n)if(!used[i]){
            val s=slots.firstOrNull{it.pose==null && !it.reserved && it.match==null}
                ?: slots.filter{!it.reserved && it.match==null}.minByOrNull{it.observed} ?: continue
            s.pose=null;s.face=-1;s.hadFace=false;s.observed=0
            s.epoch=s.epoch%8_000_000+1
            assign(s,i)
        }
        for(i in slots.indices){
            val s=slots[i]
            val t=s.match
            val prior=s.pose
            if(t==null){
                // Display-only bridge. Do not aim, acquire or score against a memory.
                if(prior!=null && s.reserved && now-s.observed<1_350_000_000L &&
                    HeadVisibilityGate.isInCameraFov(eye,view,prior.position))
                    raw[i]=prior.copy(displayOnly=true)
                continue
            }
            if(!t.outline) {s.face=key(t);s.hadFace=true}
            if(prior!=null && prior.outline!=t.outline)s.sourceChanged=now
            val p=if(prior==null || now-s.updated>1_400_000_000L)t.copy(id=i,epoch=s.epoch)
                else filter(prior,t,((now-s.updated)*1e-9f).coerceIn(.001f,.04f),eye,
                    now-s.sourceChanged<300_000_000L,s.hadFace)
            s.pose=p;s.updated=now;s.observed=max(s.observed,t.timestampNanos)
            raw[i]=p
        }
    }

    private fun filter(a:TrackedHead,b:TrackedHead,dt:Float,eye:Vector3,transition:Boolean,hadFace:Boolean):TrackedHead {
        val p=a.position
        val dx=b.position.x-p.x;val dy=b.position.y-p.y;val dz=b.position.z-p.z
        val x=p.x-eye.x;val y=p.y-eye.y;val z=p.z-eye.z
        val inv=1f/sqrt(max(.01f,x*x+y*y+z*z))
        val radial=(x*dx+y*dy+z*dz)*inv
        val range=abs(radial)
        val travel=sqrt(max(0f,dx*dx+dy*dy+dz*dz-radial*radial))
        fun gain(d:Float,dead:Float,slow:Float,fast:Float,knee:Float):Float {
            val t=((d-dead)/knee).coerceIn(0f,1f)
            return (1f-exp(-dt*(slow+(fast-slow)*t)))*
                (1f-dead/d.coerceAtLeast(dead))
        }
        val lateral=gain(travel,.0018f,14f,if(transition)31f else 73f,.048f)
        val depth=gain(range,if(b.outline).016f else .006f,5f,
            if(transition || b.outline)9f else 32f,.13f)
        val parallel=(radial*depth).coerceIn(-1.75f*dt,1.75f*dt)
        val k=min(lateral,dt*2.9f/max(.001f,travel))
        val shift=(parallel-radial*k)*inv
        val pos=Vector3(p.x+dx*k+x*shift,p.y+dy*k+y*shift,p.z+dz*k+z*shift)
        val u=a.rotation
        // Box-only estimates have no measured orientation. Preserve the last
        // reliable face rotation through a turn instead of flipping 180 degrees.
        val v=if(b.outline && hadFace)u else b.rotation
        val dot=u.x*v.x+u.y*v.y+u.z*v.z+u.w*v.w
        val err=sqrt(max(0f,2f-2f*abs(dot)))
        val f=min(gain(err,.006f,10f,36f,.14f),dt*3f/max(.001f,err))
        val sign=if(dot<0f)-f else f
        val qx=u.x*(1-f)+v.x*sign;val qy=u.y*(1-f)+v.y*sign
        val qz=u.z*(1-f)+v.z*sign;val qw=u.w*(1-f)+v.w*sign
        val m=1f/sqrt(qx*qx+qy*qy+qz*qz+qw*qw)
        val scale=if(b.outline)a.headScale else a.headScale+(b.headScale-a.headScale)*(1f-exp(-dt*3f))
        return b.copy(id=a.id,position=pos,rotation=Quat(qx*m,qy*m,qz*m,qw*m),headScale=scale,epoch=a.epoch)
    }
}
