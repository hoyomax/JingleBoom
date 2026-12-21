package com.hoyomax.xmasspace.spatial

import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.max

/** Distances are in metres. Keep the combined horizontal/vertical gaze within its eyelid-safe envelope. */
internal class HandReaction {
    var fear=0f; private set
    var horizontal=0f; private set
    var vertical=0f; private set
    private var lastId=0
    private fun proximity(d: Float, far: Float): Float {
        val u=((far-d)/(far-.03f)).coerceIn(0f,1f)
        return u*u*(3f-2f*u)
    }

    fun step(t: WinterClock, distance: Float, x: Float, y: Float) {
        if (lastId!=t.id || t.state==SimFrame.HAT_HIDDEN) {
            lastId=t.id
            fear=0f; horizontal=0f; vertical=0f
        }
        val idle=t.state==SimFrame.HAT_FLOATING
        val held=t.state==SimFrame.HAT_HELD
        val watching=(idle || held) && distance.isFinite() && distance<.36f
        val focus=when { !watching->0f; held->1f; else->proximity(distance,.36f) }
        val tension=when { !watching->0f; held->.2f; else->proximity(distance,.22f) }
        fear+=(tension-fear)*(1f-exp(-t.dt*24f))
        val ux=x/.085f
        val uy=y/.061f
        val limit=focus/max(1f,abs(ux)+abs(uy))
        val a=1f-exp(-t.dt*(if (held) 45f else 18f))
        horizontal+=(ux*limit-horizontal)*a
        vertical+=(uy*limit-vertical)*a
        if (abs(horizontal)<.0001f) horizontal=0f
        if (abs(vertical)<.0001f) vertical=0f
        if (fear<.0001f) fear=0f
    }

    fun weights(blink: List<Float>, indices: IntArray): List<Float> {
        if(indices.isEmpty() || (horizontal==0f && vertical==0f)) return blink
        val result=blink.toMutableList()
        // The three Blink shapes are successive eyelid poses, not three closure amplitudes.
        // Gaze moves the pupils only. Preserve its direction through every eyelid pose.
        val open=1f
        result[indices[0]]=max(-horizontal,0f)*open
        result[indices[1]]=max(horizontal,0f)*open
        result[indices[2]]=max(vertical,0f)*open
        result[indices[3]]=max(-vertical,0f)*open
        return result
    }
}
