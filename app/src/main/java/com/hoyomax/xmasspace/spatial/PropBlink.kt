package com.hoyomax.xmasspace.spatial

/** Samples the GingerBlink morph targets exported with the cookie model. */
internal object PropBlink {
    private val starts = floatArrayOf(.85f, 2.83f, 3.18f)
    private val time = floatArrayOf(0f,.027f,.049f,.070f,.095f,.125f,.163f,.199f,.242f,.287f)
    private val target = intArrayOf(-1,1,2,3,0,0,3,2,1,-1)
    private val open = listOf(0f,0f,0f,0f)
    fun sample(clock: Float): List<Float> {
        val t = clock % 5f
        for (start in starts) {
            val u = t-start
            if (u < 0f || u >= time.last()) continue
            for (i in 1 until time.size) {
                if (u > time[i]) continue
                val mix = (u-time[i-1])/(time[i]-time[i-1])
                return List(4) { k ->
                    (if (target[i-1] == k) 1f-mix else 0f) +
                        (if (target[i] == k) mix else 0f)
                }
            }
        }
        return open
    }
}
