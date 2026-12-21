package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import java.nio.ByteBuffer
import kotlin.math.sqrt

internal class GripSurface(bytes: ByteBuffer) {
    private val count = bytes.int.also { require(it in 1..50000) }
    val parent = IntArray(12) { bytes.int.also { p -> require(p in -1 until it) } }
    val points = FloatArray(11*count).also {
        bytes.asFloatBuffer().get(it)
        bytes.position(bytes.position()+it.size*4)
    }

    fun nearest(x: Float, y: Float, z: Float): Int {
        var best = -1
        var score = Float.MAX_VALUE
        var i = 0
        while (i < points.size) {
            val dx = x-points[i]
            val dy = y-points[i+1]
            val dz = z-points[i+2]
            val d = dx*dx+dy*dy+dz*dz
            if (d < score) { best=i; score=d }
            i+=11
        }
        return best
    }
}

/** Tracks one fixed surface patch across scale, rotation, skeletal squash, and release. */
internal class HandContact(private val slot: Int) {
    private var candidate = -1
    private var anchor = -1
    private var candidateId = -1
    private val joint = IntArray(12)
    private val chain = IntArray(12)
    private var shift = Vector3(0f,0f,0f)
    private var origin = Vector3(0f,0f,0f)
    var point = Vector3(0f,0f,0f); private set
    var local = Vector3(0f,0f,0f); private set
    var distance = Float.MAX_VALUE; private set
    var valid = false; private set

    fun clearSample() {
        valid=false
        distance=Float.MAX_VALUE
        candidate=-1
    }

    fun sample(input: FloatArray, out: FloatArray, data: WinterMotion?, mesh: Int) {
        val b=SimFrame.hatBase(slot)
        val phase=out[b].toInt()
        val id=SimFrame.winterId(out,slot)
        val h=SimFrame.IN_RIGHT_HAND
        clearSample()
        if (data==null || id==0 || input[h]<.5f || input[SimFrame.IN_INTERRUPTED]>.5f ||
            out[b+1]<.5f || out[b+10]<.08f || mesh!=SimFrame.meshId(out,slot) ||
            (phase!=SimFrame.HAT_HELD && phase!=SimFrame.HAT_FLOATING)) return
        val x=(input[h+1]+input[h+4])*.5f
        val y=(input[h+2]+input[h+5])*.5f
        val z=(input[h+3]+input[h+6])*.5f
        if (!x.isFinite() || !y.isFinite() || !z.isFinite()) return
        valid=true
        point=Vector3(x,y,z)
        val q=Quat(-out[b+6],-out[b+7],-out[b+8],out[b+9])
        val p=rotateWinter(q,Vector3(x-out[b+3],y-out[b+4],z-out[b+5]))
        val scale=out[b+10]
        local=Vector3(p.x/scale,p.y/scale,p.z/scale)
        if (phase==SimFrame.HAT_HELD) { distance=0f; return }
        if (p.x*p.x+p.y*p.y+p.z*p.z>.64f) return
        val surface=data.surfaces[id-1]
        val j=surface.nearest(local.x,local.y,local.z)
        if (j<0) return
        candidate=j
        candidateId=id
        val a=surface.points
        val dx=local.x-a[j]
        val dy=local.y-a[j+1]
        val dz=local.z-a[j+2]
        distance=sqrt(dx*dx+dy*dy+dz*dz)*scale
        if (distance < .029f && distance<input[SimFrame.IN_CONTACT_METERS]) {
            input[SimFrame.IN_CONTACT_SLOT]=slot+1f
            input[SimFrame.IN_CONTACT_METERS]=distance
        }
    }

    // Only four influences for the selected patch, and only on the held hat.
    private fun motion(g: GripSurface, rig: HatSkeletonBinding.Ready): Vector3 {
        val a=g.points
        var dx=0f; var dy=0f; var dz=0f
        for (k in 0..3) {
            val w=a[anchor+7+k]
            if(w<.00001f) continue
            var b=a[anchor+3+k].toInt()
            var n=0
            while (b>=0) { chain[n++]=joint[b]; b=g.parent[b] }
            var v=Vector3(a[anchor],a[anchor+1],a[anchor+2])
            for (i in n-1 downTo 0) {
                val t=rig.restTransforms[chain[i]]
                val q=t.quaternion
                val p=t.position
                val u=rotateWinter(Quat(-q.x,-q.y,-q.z,q.w),Vector3(v.x-p.x,v.y-p.y,v.z-p.z))
                v=Vector3(u.x/t.scale.x,u.y/t.scale.y,u.z/t.scale.z)
            }
            for (i in 0 until n) {
                val t=rig.workingTransforms[chain[i]]
                val u=rotateWinter(t.quaternion,Vector3(v.x*t.scale.x,v.y*t.scale.y,v.z*t.scale.z))
                v=Vector3(u.x+t.position.x,u.y+t.position.y,u.z+t.position.z)
            }
            dx+=(v.x-a[anchor])*w
            dy+=(v.y-a[anchor+1])*w
            dz+=(v.z-a[anchor+2])*w
        }
        return Vector3(dx,dy,dz)
    }

    fun latch(clock: WinterClock, g: GripSurface, rig: HatSkeletonBinding.Ready) {
        if (!clock.started) return
        anchor=-1
        if(clock.state!=SimFrame.HAT_HELD || candidate<0 || candidateId!=clock.id) return
        joint.fill(-1)
        rig.jointToCanonical.forEachIndexed { i, c -> if(c in 0..11) joint[c]=i }
        if(joint.any { it<0 }) return
        anchor=candidate
        origin=motion(g,rig)
    }

    fun adjust(clock: WinterClock, g: GripSurface, rig: HatSkeletonBinding.Ready, q: Quat,
               sc: Float, p: Vector3): Vector3 {
        if (clock.state==SimFrame.HAT_HELD && anchor>=0) {
            val d=motion(g,rig)
            shift=rotateWinter(q,Vector3((origin.x-d.x)*sc,(origin.y-d.y)*sc,(origin.z-d.z)*sc))
        } else if ((clock.state==SimFrame.HAT_FLYING || clock.state==SimFrame.HAT_FLOATING) &&
            clock.seconds<.12f) {
            val k=(1f-clock.dt*34f).coerceIn(0f,1f)
            shift=Vector3(k*shift.x,k*shift.y,k*shift.z)
        } else {
            shift=ZERO
            return p
        }
        return Vector3(p.x+shift.x,p.y+shift.y,p.z+shift.z)
    }
    private companion object { val ZERO=Vector3(0f,0f,0f) }
}
