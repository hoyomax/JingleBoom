package com.hoyomax.xmasspace.spatial

import java.nio.IntBuffer
import org.junit.Assert.*
import org.junit.Test

class FxMeshPlanTest {
    @Test fun everyTierHasValidIndicesAndFullPeakCapacity() {
        val g=VolumeGeometry()
        val plans=listOf(FxMeshPlan(g.solid),FxMeshPlan(g.light,true),
            FxMeshPlan(FlightTrails().batch),FxMeshPlan(GoldDust().batch))
        for(plan in plans) {
            val max=plan.data.packed.size/12
            assertEquals(max,plan.triangles.last())
            for(tier in plan.triangles.indices) {
                val size=plan.words(tier)
                val triangles=plan.triangles[tier]
                val vertices=size/plan.stride
                for(i in 0 until triangles*3) {
                    val index=plan.index(i)
                    assertTrue(index in 0 until vertices && index<65536)
                    if(plan.data.atlas)assertEquals(i/6*4+intArrayOf(0,1,2,2,1,3)[i%6],index)
                    else if(!plan.cones)assertEquals(i,index)
                }
                plan.idle()
                plan.data.used=triangles*12
                assertEquals(tier,plan.choose())
            }
            plan.data.used=max*12
            assertEquals(plan.full,plan.choose())
        }
    }
    @Test fun growthIsImmediateButShortDipsDoNotSwitchMeshes() {
        val g=VolumeGeometry()
        val plan=FxMeshPlan(g.solid)
        fun pick(n:Int):Int {g.solid.used=n*12;return plan.triangles[plan.choose()]}
        assertEquals(192,pick(120))
        assertEquals(448,pick(194))
        repeat(3){assertEquals(448,pick(160))}
        assertEquals(448,pick(198))
        repeat(3){assertEquals(448,pick(176))}
        assertEquals(192,pick(176))
        assertEquals(5200,pick(5200))
        plan.idle()
        assertEquals(192,pick(8))
    }
    @Test fun indexedLightConesReproduceEveryVertexAndClearOldTails() {
        val g=VolumeGeometry()
        val plan=FxMeshPlan(g.light,true)
        val target=IntBuffer.allocate(plan.words(plan.full))
        g.origin(-.22f,1.33f,-1.2f,.91f,.39f)
        for(count in intArrayOf(1,170,3,1,2,1,64,5,31,169,0,1)) {
            g.light.reset()
            repeat(count){g.aura(.01f*it,.001f*it,.02f,.04f+.0004f*it,0x42a3f1,.65f)}
            val tier=plan.choose()
            plan.prepare()
            target.clear();plan.write(tier,target)
            assertEquals(plan.words(tier),target.position())
            assertEquals(count*96,g.light.used)
            for(i in 0 until plan.triangles[tier]*3)for(j in 0..3) {
                val source=i*4+j
                assertEquals(if(source<g.light.used)g.light.packed[source] else 0,target[plan.index(i)*4+j])
            }
        }
    }
    @Test fun loadingWhileSimulationRunsLeavesNoGhostTriangles() {
        val b=VolumeBuffer(5200)
        val plan=FxMeshPlan(b)
        repeat(7800){b.vertex(.2f,1.2f,-.5f,42)}
        // Simulate a frame generated while the GPU stream is still loading.
        b.reset()
        repeat(30){b.vertex(.07f,1f,-.7f,17)}
        plan.prepare()
        val dest=IntBuffer.allocate(plan.words(plan.full))
        plan.write(plan.full,dest)
        for(i in 0 until b.used)assertEquals(b.packed[i],dest[i])
        for(i in b.used until dest.position())assertEquals(0,dest[i])
    }
}
