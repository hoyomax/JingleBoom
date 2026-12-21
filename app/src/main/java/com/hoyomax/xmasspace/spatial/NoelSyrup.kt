package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** HoneyLens target order comes from key_glass.py. Normalized barycentric weights
 * preserve the bottom fillet, bubble radii and the 10 mm deep optical column. */
internal class NoelSyrup {
    val weights=mutableListOf(0f,1f,0f,0f)
    fun sample(amount:Float) {
        val f=amount.coerceIn(0f,1f)
        val pool=16f/124f
        val shallow=(1f-f/pool).coerceAtLeast(0f)
        val rise=((f-pool)/(1f-pool)).coerceIn(0f,1f)
        // Use the fill fraction as the clock. No idle wobble at a held level,
        // and no tilt of the glass, label or already settled liquid.
        val swell=min(rise,.53f*sin(PI.toFloat()*rise).coerceAtLeast(0f))
        val wave=.5f+.5f*sin(11.8f*rise-.54f)
        weights[0]=1f-rise-shallow
        weights[1]=shallow
        weights[2]=swell*wave
        weights[3]=swell*(1f-wave)
    }
}
