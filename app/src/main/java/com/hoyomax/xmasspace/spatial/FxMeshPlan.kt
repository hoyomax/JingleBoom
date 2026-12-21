package com.hoyomax.xmasspace.spatial

import java.nio.IntBuffer

/** Every stream keeps a full-capacity mesh. Smaller meshes only replace unused
 * degenerate triangles. Never trim an active vertex or split a batch. */
internal class FxMeshPlan(val data:VolumeBuffer, val cones:Boolean=false) {
    private val max=data.indices?.let{it.size/3} ?: (data.packed.size/12)
    val triangles=when {
        data.indices!=null -> intArrayOf(max)
        cones && max==1360 -> intArrayOf(48,256,512,1360)
        !data.atlas && max==5200 -> intArrayOf(192,448,896,1536,2816,5200)
        data.atlas && max==768 -> intArrayOf(256,480,768)
        data.atlas && max==176 -> intArrayOf(128,176)
        else -> intArrayOf(max)
    }
    val full=triangles.lastIndex
    private var smaller=0
    private var selected=-1
    private val compact=if(cones)IntArray(max/8*40) else null
    private var lastWords=0
    val stride=if(data.atlas)6 else 4

    init {
        require(!cones || (!data.atlas && max%8==0))
        require(!data.atlas || data.indices!=null || max%2==0)
    }

    // The first nine cone perimeter samples include both ends. Preserve
    // sample 8 separately from sample 0 (sin(2*pi) is not exactly zero).
    fun index(i:Int):Int = when {
        data.indices!=null -> data.indices[i]
        cones -> (i/24)*10+when(i%3){0->0;1->1+i%24/3;else->2+i%24/3}
        data.atlas -> (i/6)*4+when(i%6){0->0;1,4->1;2,3->2;else->3}
        else -> i
    }
    fun words(tier:Int)=if(data.indices!=null)data.packed.size else if(cones)triangles[tier]/8*40 else triangles[tier]*12

    fun idle(){selected=-1;smaller=0}

    /** Grow on the current frame. Require four samples below the next
     * threshold to shrink, avoiding mesh swaps at a fluctuating boundary. */
    fun choose():Int {
        val need=data.used
        var best=0
        while(best<full && triangles[best]*12<need)best++
        if(selected<=best || ++smaller>=4) {
            selected=best
            smaller=0
        }
        return selected
    }

    fun prepare() {
        data.seal()
        val target=compact ?: return
        val source=data.packed
        var start=0
        var end=0
        while(start<data.used) {
            // Preserve centre and the first two rim vertices, then just
            // the final rim vertex of each following triangle.
            source.copyInto(target,end,start,start+12)
            end+=12
            var last=start+20
            while(last<start+96) {
                target[end]=source[last];target[end+1]=source[last+1]
                target[end+2]=source[last+2];target[end+3]=source[last+3]
                end+=4;last+=12
            }
            start+=96
        }
        if(end<lastWords)target.fill(0,end,lastWords)
        lastWords=end
    }
    fun write(tier:Int,buffer:IntBuffer) {
        buffer.put(compact ?: data.packed,0,words(tier))
    }
}
