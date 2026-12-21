package com.hoyomax.xmasspace.spatial

import java.io.File
import java.io.DataInputStream
import org.junit.Assert.*
import org.junit.Test
import kotlin.math.*

/** Off-device rehearsal with the same landing track shipped to the headset.
 * Hand samples are synthetic and all coordinates are in stage metres. */
class NoelFlowTest {
    private val s=SimFrame
    private val dt=1f/90f
    private fun asset(path:String):DataInputStream {
        val rel="src/main/assets/"+path
        val file=File(rel).takeIf{it.isFile} ?: File("app/"+rel)
        return DataInputStream(file.inputStream().buffered())
    }

    @Test fun snapLandingRightPalmLeftPressPickupAndRepeatWithNewPayload() {
        val positions=Array(180){FloatArray(7)}
        asset("launcher/landing.bin").use { MagneticMount.readLanding(it,positions) }
        val mount=MagneticMount(positions)
        val eye=GiftPose().apply { set(0f,1.60f,0f) }
        val arm=GiftPose().apply { set(.22f,1.34f,-.41f,0f,-.70710678f,0f,.70710678f) }
        val gun=GiftPose()
        val m=NoelMotion()
        val input=s.createInputBuffer(true)
        val hand=s.IN_RIGHT_HAND
        fun step() {
            m.begin(input,dt,eye,false)
            if(!m.started)return
            mount.step(input,eye,0f,dt,arm,gun)
            m.drive(input,dt,true)
        }
        repeat(200){step()}
        assertFalse(m.started)
        assertTrue(mount.time<0f)
        input[0]=1f; input[1]=.08f; input[4]=.15f; input[7]=.08f
        step();input[7]=.015f;step()
        assertTrue(gun.y>eye.y && m.pose.y>eye.y)
        input[0]=0f
        repeat(150){step()}
        assertTrue(mount.armed && !m.ready)
        assertTrue(gun.x in .28f.. .53f && gun.z in -1.1f..-.72f && gun.y in .08f.. .24f)
        val palmX=gun.x
        // Fully spread palm with the normal pointed down and forward.
        fun point(k:Int,x:Float,y:Float) {
            input[hand+k]=palmX+x;input[hand+k+1]=1.18f+.5f*y;input[hand+k+2]=-.32f-.8660254f*y
        }
        input[hand]=1f
        point(1,-.095f,.095f);point(4,-.049f,.173f);point(7,0f,.19f)
        point(30,.037f,.17f);point(33,.065f,.148f)
        point(18,0f,0f);point(21,0f,.09f);point(24,-.035f,.093f);point(27,.035f,.07f)
        point(14,0f,.044f)
        repeat(82){step()}
        assertTrue(mount.mounted && m.ready)
        assertTrue(abs(gun.x-arm.x)<.03f)
        val handPos=GiftPose()
        fun touchKey(n:Int,depth:Float) {
            val angle=(n-2+m.wheel.phase)*NoelWheel.STEP
            val r=NoelWheel.FACE-depth
            handPos.set(0f,-sin(angle)*r,cos(angle)*r)
            handPos.parent(m.pose)
            input[0]=1f
            input[1]=handPos.x+.06f;input[2]=handPos.y;input[3]=handPos.z
            input[4]=handPos.x;input[5]=handPos.y;input[6]=handPos.z
            for(k in intArrayOf(7,18,21,24,27,30,33)) {
                input[k]=handPos.x;input[k+1]=handPos.y
                input[k+2]=handPos.z+when(k){18->.175f;21,24,27->.077f;else->.113f}
            }
            step()
        }
        for(n in listOf(2,3,13,17,0,1)) {
            touchKey(m.wheel.front,-.10f)
            if(n!=m.wheel.front) {
                repeat(5){touchKey(n,.006f)}
                repeat(60){touchKey(m.wheel.front,-.10f)}
                assertEquals(0f,m.wheel.phase,0f)
                assertEquals(0f,m.wheel.fill,0f)
            }
            repeat(6){touchKey(n,.012f)}
            assertEquals(NoelWheel.Mode.FILL,m.wheel.mode)
            repeat(131){touchKey(n,.012f)}
            assertEquals(NoelWheel.Mode.OUTPUT,m.wheel.mode)
            input[0]=0f
            repeat(280){step()}
            assertTrue(m.wheel.offered)
            assertEquals(n,m.wheel.selected)
            val key=CatalogueItem.entries[n]
            val gift=GiftPose()
            m.delivery(gift,eye,.23f)
            val finger=GiftPose().apply {set(.68f*gift.x,eye.y+.68f*(gift.y-eye.y),.68f*gift.z)}
            assertTrue(AirPick.score(eye,finger,gift,.11f)<Float.MAX_VALUE)
            val seat=ChamberSize.scale(gift.scale,1f,1.18f,.12f,.845f)
            assertTrue(seat<gift.scale)
            val lip=GiftPose();LauncherAim.bore(lip,gun)
            val b=s.targetBase(0)
            input[b]=1f;input[b+1]=1f
            input[b+2]=lip.x;input[b+3]=lip.y+.075f;input[b+4]=lip.z-1.9f
            input[b+9]=1f;input[s.IN_EPOCHS]=4f
            val sight=LaserAim()
            assertTrue(sight.update(input,lip,key,false))
            assertTrue(sight.update(input,lip,key,true))
            LauncherAim.fireLoad(input,sight,key,0)
            assertEquals(s.CMD_FIRE_LOAD,input[s.IN_COMMAND].toInt())
            assertEquals(key.key*10,input[s.IN_COMMAND_ARG].toInt())
            assertEquals(1f,input[s.IN_LAUNCH_TARGET],.001f)
            input[s.IN_COMMAND]=0f
            m.wheel.consume()
            repeat(340){step()}
            assertEquals(NoelWheel.Mode.IDLE,m.wheel.mode)
        }
    }

    @Test fun ballisticDropTouchesDownThenSleepsAndReleases() {
        val rows=Array(180){FloatArray(7)}
        asset("launcher/landing.bin").use { MagneticMount.readLanding(it,rows);assertEquals(-1,it.read()) }
        for((i,r) in rows.withIndex()) {
            assertTrue(r.all{it.isFinite()})
            assertEquals(1f,(3..6).sumOf{(r[it]*r[it]).toDouble()}.toFloat(),.00001f)
            if(i>0) assertTrue((3..6).sumOf{(r[it]*rows[i-1][it]).toDouble()}>.995)
        }
        // Check acceleration at the same local mass centre as the solver.
        fun y(i:Int):Float {
            val r=rows[i];val x=r[3];val y=r[4];val z=r[5];val w=r[6]
            return r[1]+.042f*(x*y+z*w)-.008f*(1-2*(x*x+z*z))+.016f*(y*z-x*w)
        }
        for(i in 10..55)assertEquals(-9.81f,(y(i+10)-2*y(i)+y(i-10))*81f,.01f)
        val impact=ceil(MagneticMount.FIRST*90f).toInt()
        assertTrue(y(impact-2)-y(impact-1)>.07f && y(impact+2)>y(impact)-.04f)
        assertTrue(rows[145][0]-rows[impact][0] in .15f.. .34f)
        assertArrayEquals(rows[145],rows[144],.00001f)
        assertTrue(rows[179][1]>rows[145][1]+.04f)
    }

    @Test fun secondaryMotionSettlesOntoTheActualClosedPose() {
        val controls=mutableMapOf<String,FloatArray>()
        asset("launcher/controls.bin").use { f ->
            assertEquals(1,f.readInt());val count=f.readInt();assertEquals(192,f.readInt())
            repeat(count) {
                val name=f.readUTF();val width=f.readUnsignedByte()
                val v=FloatArray(192*width){f.readFloat()}
                if(width==4)controls[name]=v.copyOfRange(28*4,29*4)
            }
        }
        asset("launcher/settle.bin").use { f ->
            assertEquals(1,f.readInt());assertEquals(7,f.readInt())
            repeat(7) {
                val idle=controls.remove(f.readUTF())!!
                val v=Array(146){FloatArray(4){f.readFloat()}}
                assertArrayEquals(idle,v.last(),.00001f)
                assertTrue((66..104).any { i -> (0..3).any { abs(v[i][it]-idle[it])>.03f } })
            }
            assertEquals(-1,f.read())
        }
    }

    @Test fun packedExhaustUses60GuardedFramesPerLayer() {
        asset("noel/jet_b.bin").use { f ->
            assertEquals(0x4e4a4232,f.readInt())
            repeat(5){layer ->
                val port=layer==4
                if(port)for(phase in intArrayOf(0,21,43)) {
                    assertEquals(phase,f.readInt())
                    assertTrue(f.readFloat() in .2f..1f)
                    assertTrue(f.readFloat() in .03f.. .45f)
                    assertTrue(f.readFloat().isFinite())
                }
                val ground=layer==3
                val n=f.readInt()
                val indices=if(layer>=3)6 else 48
                assertEquals(indices,f.readInt())
                assertEquals(if(ground || port)4 else 18,n)
                repeat(indices){assertTrue(f.readInt() in 0 until n)}
                repeat(60){frame ->
                    var top=0f
                    repeat(n){vertex->
                        val x=f.readFloat();val y=f.readFloat();val z=f.readFloat()
                        if(port){
                            assertTrue(x in 0f..1f && abs(y)<=1f && z==0f)
                        }else if(ground){
                            assertTrue(abs(x) in .35f.. .75f && abs(z) in .35f.. .75f)
                            assertEquals(0f,y,.0001f)
                        }else assertTrue(abs(x)<.36f && abs(z)<.36f && abs(y+.25f)<.36f)
                        val cols=if(port)6 else 10
                        val rows=if(port)10 else 6
                        val u=f.readFloat()*cols-frame%cols
                        val v=(1f-f.readFloat())*rows-frame/cols
                        if(layer<3) {
                            assertEquals(layer*.0003f,z,.00001f)
                            if(vertex==0){top=abs(x);assertTrue(y>-.01f && v<.01f)}
                            if(vertex==n-1)assertTrue(y<-.25f && v>.99f && abs(x)<.62f*top)
                        }
                        assertTrue(u in .003f.. .997f && v in .004f.. .996f)
                    }
                }
            }
            assertEquals(-1,f.read())
        }
    }
}
