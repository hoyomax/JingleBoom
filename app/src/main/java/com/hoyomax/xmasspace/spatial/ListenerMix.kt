package com.hoyomax.xmasspace.spatial

import kotlin.math.sqrt

/** Positions in metres in stageRoot space. PICO handles binaural direction.
 * Use one bounded curve for object audio and the compatibility mixer so that
 * a nearby chamber can't overwhelm a wish displayed several metres away. */
internal class ListenerMix {
    private var x=0f; private var y=0f; private var z=0f
    private var rx=1f; private var ry=0f; private var rz=0f

    fun pose(hx:Float,hy:Float,hz:Float,qx:Float,qy:Float,qz:Float,qw:Float) {
        if (!(hx+hy+hz+qx+qy+qz+qw).isFinite()) return
        x=hx;y=hy;z=hz
        rx=1f-2f*(qy*qy+qz*qz)
        ry=2f*(qx*qy+qz*qw)
        rz=2f*(qx*qz-qy*qw)
    }

    fun distance(p:GiftPose):Float {
        val a=p.x-x;val b=p.y-y;val c=p.z-z
        return sqrt(a*a+b*b+c*c)
    }

    fun pan(p:GiftPose,d:Float):Float =
        (((p.x-x)*rx+(p.y-y)*ry+(p.z-z)*rz)/d.coerceAtLeast(.18f)).coerceIn(-1f,1f)

    fun gain(d:Float):Float = if(!d.isFinite()) 0f else
        1f/(1f+.119f*(d-.38f).coerceAtLeast(0f))

    // A gentle reduction when effects overlap. Background beds already have
    // their own lower faders. Keep the first two foreground voices expressive.
    fun headroom(sum:Float):Float = .96f / sqrt((sum/1.5f).coerceAtLeast(1f))
}

/** One accepted pinch and one committed chamber entry, keyed by catalogue,
 * never by button order or by the mutable native slot. */
internal class GiftSounds {
    private var remote=-1
    private var chamber=-1
    private var seatAt=-1f
    fun grab(key:Int,pull:Boolean):Int {
        remote=if(pull)key else -1
        return if(pull)-1 else key
    }
    fun arrived():Int {
        val key=remote
        remote=-1
        return key
    }
    fun drop(key:Int,time:Float) {
        chamber=key;seatAt=time+.198f
        remote=-1
    }
    fun seat(time:Float):Int {
        if (chamber<0 || time<seatAt) return -1
        val key=chamber
        chamber=-1
        return key
    }
    fun clear() { remote=-1;chamber=-1 }
}
