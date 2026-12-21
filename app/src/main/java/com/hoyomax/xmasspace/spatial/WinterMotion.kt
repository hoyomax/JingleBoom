package com.hoyomax.xmasspace.spatial

import android.content.res.AssetManager
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Transform
import com.pico.spatial.core.math.Vector3
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.sqrt
import org.json.JSONArray
import org.json.JSONObject

internal fun JSONArray.triple() = Vector3(getDouble(0).toFloat(),getDouble(1).toFloat(),getDouble(2).toFloat())

internal class WinterMotion(assets: AssetManager) {
    private val meta = assets.open("winter/catalogue.json").bufferedReader().use { JSONObject(it.readText()) }
    private val hats = meta.getJSONArray("hats")
    val tree = meta.getJSONObject("tree")
    val shift = meta.getJSONArray("shift").triple()
    val kicks = meta.getJSONArray("kicks").let { a -> IntArray(a.length()) { a.getInt(it) } }
    val offset = Array(12) { i ->
        val a = hats.getJSONObject(i).getJSONArray("fit")
        Vector3(a.getDouble(0).toFloat()*.001f, a.getDouble(1).toFloat()*.001f, a.getDouble(2).toFloat()*.001f)
    }
    val scale = FloatArray(12) { hats.getJSONObject(it).getJSONArray("fit").getDouble(3).toFloat() }
    val centers=Array(12) { i -> hats.getJSONObject(i).optJSONArray("center")?.triple() ?: Vector3(0f,0f,0f) }
    val indices=Array(12) { i ->
        val mapping=hats.getJSONObject(i).optJSONArray("indices")
        IntArray(mapping?.length() ?: 0) { mapping!!.getInt(it) }
    }
    private val tremor=FloatArray(12*90*7).also {
        val bytes=assets.open("winter/fear.f32").use { src -> src.readBytes() }
        require(bytes.size==it.size*4)
        ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer().get(it)
    }
    val eyes = Array(12) { i ->
        val a = hats.getJSONObject(i).getJSONArray("blink")
        Array(a.length()) { k ->
            val row = a.getJSONArray(k)
            List(row.length()) { row.getDouble(it).toFloat() }
        }
    }
    val surfaces = assets.open("winter/grip.bin").use { stream ->
        val bytes = ByteBuffer.wrap(stream.readBytes()).order(ByteOrder.LITTLE_ENDIAN)
        Array(12) { GripSurface(bytes) }.also { check(!bytes.hasRemaining()) }
    }
    private val poses = FloatArray(12*540*12*7)
    init {
        val bytes = assets.open("winter/motion.f32").use { it.readBytes() }
        require(bytes.size == poses.size * 4)
        ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer().get(poses)
    }

    fun react(t: WinterClock, time: Float, fear: Float, base: Transform): Transform {
        if (fear<=0f) return base
        val i=((t.id-1)*90+(time*90f).toInt()%90)*7
        val p=base.position
        val r=base.quaternion
        val v=Vector3(p.x+fear*tremor[i],p.y+fear*tremor[i+1],p.z+fear*tremor[i+2])
        val x=fear*tremor[i+3]
        val y=fear*tremor[i+4]
        val z=fear*tremor[i+5]
        val w=sqrt(maxOf(0f,1f-x*x-y*y-z*z))
        val rot=Quat(r.w*x+r.x*w+r.y*z-r.z*y,r.w*y-r.x*z+r.y*w+r.z*x,
            r.w*z+r.x*y-r.y*x+r.z*w,r.w*w-r.x*x-r.y*y-r.z*z)
        return Transform(v,rot,base.scale)
    }

    fun pose(t: WinterClock, bone: Int, rest: Transform): Transform {
        val p = rest.position
        val r = rest.quaternion
        if (t.id == 6 && bone == 1) {
            val u = t.temperature
            if (u == 0f) return rest
            return Transform(Vector3(p.x+u*shift.x,p.y+u*shift.y,p.z+u*shift.z),r,rest.scale)
        }
        if (t.state == SimFrame.HAT_FLOATING) return rest
        val fr = t.frame.toInt()
        val i = (((t.id-1)*540+fr)*12+bone)*7
        val j = if (fr < 539) i+84 else i
        val u = t.frame - fr
        val a = 1f-u
        val dx = a*poses[i]+u*poses[j]
        val dy = a*poses[i+1]+u*poses[j+1]
        val dz = a*poses[i+2]+u*poses[j+2]
        var dot = 0f
        for (k in 3..6) dot += poses[i+k]*poses[j+k]
        val b = if (dot < 0f) -u else u
        val vx = a*poses[i+3]+b*poses[j+3]
        val vy = a*poses[i+4]+b*poses[j+4]
        val vz = a*poses[i+5]+b*poses[j+5]
        val vw = a*poses[i+6]+b*poses[j+6]
        if (vx*vx+vy*vy+vz*vz+dx*dx+dy*dy+dz*dz < 1e-11f) return rest
        val norm = 1f/sqrt(vx*vx+vy*vy+vz*vz+vw*vw)
        val q = Quat(
            norm*(r.w*vx+r.x*vw+r.y*vz-r.z*vy),
            norm*(r.w*vy-r.x*vz+r.y*vw+r.z*vx),
            norm*(r.w*vz+r.x*vy-r.y*vx+r.z*vw),
            norm*(r.w*vw-r.x*vx-r.y*vy-r.z*vz)
        )
        return Transform(Vector3(p.x+dx,p.y+dy,p.z+dz),q,rest.scale)
    }
}
