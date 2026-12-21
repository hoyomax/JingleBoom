package com.hoyomax.xmasspace.spatial

import ai.onnxruntime.*
import android.content.res.AssetManager
import android.util.Log
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicReference
import kotlin.math.abs
import kotlin.math.min

/** Off the camera and render threads. One pending exposure maximum. The network
 * returns head rectangles, including profiles and the back of the head. */
internal class CrownDetector(private val assets:AssetManager) {
    class Box(val x:Float,val y:Float,val w:Float,val h:Float,val score:Float) {
        val patch=CrownPatch(640,480)
    }
    class Result(val time:Long,val boxes:List<Box>)
    private val next=AtomicReference<Result?>(null)
    private val busy=AtomicBoolean()
    private val worker=Executors.newSingleThreadExecutor()
    private val pixels=IntArray(640*480)
    private val side=640
    private val plane=side*side
    private var session:OrtSession?=null
    private var tensor:OnnxTensor?=null
    private val buffer=ByteBuffer.allocateDirect(3*plane*4).order(ByteOrder.nativeOrder()).asFloatBuffer()
    private var last=0L
    private var count=0
    @Volatile private var failed=false
    @Volatile private var closed=false
    fun take()=next.getAndSet(null)
    @Synchronized fun offer(rgb:IntArray,time:Long,hasFace:Boolean){
        if(closed || failed || time-last<(if(hasFace)245_000_000L else 145_000_000L) ||
            !busy.compareAndSet(false,true))return
        last=time
        rgb.copyInto(pixels)
        worker.execute {
            try {
                val start=System.nanoTime()
                if(session==null){
                    android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_BACKGROUND)
                    val env=OrtEnvironment.getEnvironment()
                    OrtSession.SessionOptions().use {
                        it.setIntraOpNumThreads(2);it.setInterOpNumThreads(1)
                        it.addConfigEntry("session.intra_op.allow_spinning","0")
                        it.addConfigEntry("session.inter_op.allow_spinning","0")
                        session=env.createSession(assets.open("crown/heads.onnx").use{stream->stream.readBytes()},it)
                    }
                    tensor=OnnxTensor.createTensor(env,buffer,longArrayOf(1,3,640,640))
                }
                // Rectified input is 640x480. The model was trained with a direct
                // square resize. Keep the original pixel grid for stereo sampling.
                for(row in 0 until side){
                    val j=(row*3+2)/4*640
                    var k=row*side
                    for(i in j until j+side){
                        val v=pixels[i]
                        buffer.put(k,((v ushr 16) and 255)*(1f/255))
                        buffer.put(k+plane,((v ushr 8) and 255)*(1f/255))
                        buffer.put(k+plane*2,(v and 255)*(1f/255))
                        k++
                    }
                }
                val hits=ArrayList<Box>()
                session!!.run(mapOf("pixel_values" to tensor!!)).use { out ->
                    val scores=(out.get("scores").get() as OnnxTensor).floatBuffer
                    val boxes=(out.get("boxes").get() as OnnxTensor).floatBuffer
                    for(i in 0 until scores.remaining()){
                        val score=scores.get(i)
                        if(score !in .56f..1f)continue
                        val x=boxes.get(4*i)*640;val y=boxes.get(4*i+1)*480
                        val w=boxes.get(4*i+2)*640;val h=boxes.get(4*i+3)*480
                        if(!accept(x,y,w,h))continue
                        hits.add(Box(x,y,w,h,score))
                    }
                }
                val distinct=ArrayList<Box>()
                for(b in hits.sortedByDescending { it.score }){
                    if(distinct.any {abs(it.x-b.x)<.48f*min(it.w,b.w) &&
                            abs(it.y-b.y)<.48f*min(it.h,b.h)})continue
                    b.patch.remember(pixels,time,b.x,b.y-.08f*b.h,b.w,b.x,b.y,small=true)
                    distinct.add(b)
                    if(distinct.size==SimFrame.MAX_TARGETS)break
                }
                if(!closed)next.set(Result(time,distinct))
                if(count++%24==0)Log.i("XmasSpace","Crown boxes=${distinct.size} inferMs=${(System.nanoTime()-start)/1000000}")
            }catch(e:Throwable){
                failed=true
                Log.e("XmasSpace","Crown detector unavailable, preserving face tracking",e)
            }finally{busy.set(false)}
        }
    }
    @Synchronized fun close(){
        if(closed)return
        closed=true
        next.set(null)
        worker.execute {tensor?.close();session?.close();pixels.fill(0)}
        worker.shutdown()
    }
    companion object {
        // Two independent network detections remain the normal path. A
        // high-confidence proposal can also be confirmed by pixel correlation
        // in a subsequent camera exposure instead of waiting another ~300 ms.
        fun support(hits:Int,score:Float,matched:Boolean,age:Long):Int =
            if(hits==1 && score>=.84f && matched && age in 30_000_000L..570_000_000L)2 else hits

        fun accept(x:Float,y:Float,w:Float,h:Float)=w in 13f..320f && h in 16f..375f &&
            w/h in .49f..1.46f && x in w*.45f..640f-w*.45f && y in h*.48f..480f-h*.40f
        fun range(w:Float,h:Float,fx:Float,fy:Float):Float =
            .32f*fx*.171f/w + .68f*fy*.232f/h
    }
}
