package com.hoyomax.xmasspace.spatial

import java.io.DataInputStream
import java.io.File
import kotlin.math.*
import org.junit.Test
import org.junit.Assert.*

class NoelMarqueeTest {
    @Test fun everyKeyPublishesMovingGeometryForAllThirtySixWindows(){
        for(i in 0..17){
            val lights=NoelLights()
            val b=lights.data
            val angle=(i-2)*NoelWheel.STEP
            val sn=sin(angle);val cs=cos(angle)
            val visited=HashSet<Int>()
            for(tick in 0..108){
                lights.step(tick/36f,0f,0f)
                lights.key(i,-1f,i,1f)
                assertTrue(b.used in 24..(36*24))
                val a=b.packed
                var best=-1f;var centreX=0f;var centreY=0f
                for(j in 0 until b.used step 24){
                    fun at(k:Int)=Float.fromBits(a[j+k])
                    val x=(at(0)+at(18))*.5f
                    val y=(at(1)+at(19))*.5f
                    val z=(at(2)+at(20))*.5f
                    val h=cs*y+sn*z
                    val depth=cs*z-sn*y-NoelWheel.KEY_RADIUS+NoelWheel.TRAVEL
                    assertTrue(depth in .0404f.. .041f)
                    val strength=(a[j+3] and 255).toFloat()
                    if(strength>best){best=strength;centreX=x;centreY=h}
                }
                val near=NoelOptics.cells.indexOfFirst{abs(it.x-centreX)<.00002f && abs(it.y-centreY)<.00002f}
                assertTrue(near in 0..35)
                visited.add(near)
            }
            assertEquals(36,visited.size)
        }
    }
    @Test fun simultaneousGoldFlashAndIdleNeverOverflow(){
        val lights=NoelLights()
        for(j in 0..120){
            lights.step(j/90f,.6f,10f)
            for(i in 0..17)lights.key(i,j/90f,16,0f)
            assertTrue(lights.data.used in 1..lights.data.packed.size)
            lights.data.seal()
            assertTrue(lights.data.packed.drop(lights.data.used).all{it==0})
        }
    }
    @Test fun amberBodyAndBubblesRemainBetweenBadgeAndGlassThroughoutEveryPress(){
        val path="src/main/assets/noel/honey.bin"
        val file=File(path).takeIf{it.isFile} ?: File("app/"+path)
        val lens=DataInputStream(file.inputStream().buffered()).use{NoelHoney(it)}
        for(i in 0..17){
            val angle=(i-2)*NoelWheel.STEP
            val sn=sin(angle);val cs=cos(angle)
            var last=-1f
            for(n in 1..90){
                val f=n/90f
                val travel=if(n%2==0)1f else .34f
                lens.pose(i,travel,f)
                for(layer in listOf(lens.body,lens.air)){
                    val p=layer.data.packed
                    val plan=FxMeshPlan(layer.data)
                    plan.prepare()
                    assertEquals(p.size,plan.words(plan.full))
                    assertEquals(layer.data.indices!!.size,plan.triangles.single()*3)
                    for(j in layer.data.indices.indices)assertTrue(plan.index(j) in 0 until layer.vertices)
                    var top=-1f;var bottom=1f
                    for(j in p.indices step 6){
                        val y=Float.fromBits(p[j+1])
                        val z=Float.fromBits(p[j+2])
                        val h=cs*y+sn*z+.0625f
                        val d=cs*z-sn*y-NoelWheel.KEY_RADIUS+travel*NoelWheel.TRAVEL
                        assertTrue(d in .0405f.. .0512f)
                        top=max(top,h);bottom=min(bottom,h)
                    }
                    if(layer===lens.body){
                        assertEquals(0f,bottom,.00001f)
                        assertTrue(top>last)
                        assertEquals(f*.124f,top,.0082f)
                        last=top
                    }
                }
            }
            assertTrue(last>.123f)
        }
    }
}
