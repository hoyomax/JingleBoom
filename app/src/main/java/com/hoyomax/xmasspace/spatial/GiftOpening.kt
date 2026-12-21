package com.hoyomax.xmasspace.spatial

import android.content.res.AssetManager
import android.util.Log
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import org.json.JSONArray
import org.json.JSONObject

/** Compressed basket models are reserved for the impact shot and streaming fallback. */
internal class GiftOpening(private val stage: Entity) {
    private class Visual(model: Entity, name: String) {
        val root=Entity()
        private val tr: TransformComponent
        private val previous=GiftPose()
        private var drawn=false
        init {
            root.enabled=false
            root.setName(name)
            val transform=TransformComponent()
            root.components.set(transform)
            tr=root.components[TransformComponent::class.java] ?: transform
            root.addChild(model)
        }
        fun show(p: GiftPose) {
            val visible=p.scale>.002f
            if (!visible) {
                if (root.selfEnabled) root.enabled=false
                return
            }
            val old=previous
            if (!drawn || old.x!=p.x || old.y!=p.y || old.z!=p.z)
                tr.setPosition(Vector3(p.x,p.y,p.z))
            if (!drawn || old.qx!=p.qx || old.qy!=p.qy || old.qz!=p.qz || old.qw!=p.qw)
                tr.setQuaternion(Quat(p.qx,p.qy,p.qz,p.qw))
            if (!drawn || old.scale!=p.scale || old.sy!=p.sy || old.sz!=p.sz)
                tr.setScaleVector(Vector3(p.scale,p.scale*p.sy,p.scale*p.sz))
            old.set(p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.scale)
            old.sy=p.sy; old.sz=p.sz
            drawn=true
            if (!root.selfEnabled) root.enabled=true
        }
    }

    private val visuals=arrayOfNulls<Visual>(21)
    private var flight: GiftFlight?=null
    private var geometry: Array<FloatArray>?=null
    private var last=-1f
    private var retire=18
    private val display=Array(18) { GiftPose() }
    // The rear arc uses the very same PBR files and blink, skin, lamps and pendant drivers.
    // Independent of the six active projectile channels. No additional native physics slots.
    private val shelf=arrayOfNulls<SantaHatRig>(SimFrame.WINTER_COUNT)
    private val shelfFrame=SimFrame.createOutputBuffer()
    private val noTarget=arrayOfNulls<TrackedHead>(SimFrame.MAX_TARGETS)
    fun flushShelf(){
        for(rig in shelf) if(rig!=null && rig.root.selfEnabled)rig.flushSkeletonPose()
    }
    private fun showShelf(out:FloatArray,foreground:Int,motion:WinterMotion?,loader:StageLoad,
                          post:Boolean,viewer:Vector3):Int {
        if(out.size<SimFrame.DISPLAY_SIZE || motion==null)return foreground
        var used=foreground
        shelfFrame[SimFrame.OUT_CLOCK]=out[SimFrame.OUT_CLOCK]
        val dest=SimFrame.hatBase(0)+3
        for(i in shelf.indices){
            val b=SimFrame.OUTPUT_SIZE+8*i
            if((foreground and (1 shl i))!=0 || out[b+7]<.001f){
                val rig=shelf[i]
                if(rig!=null && rig.root.selfEnabled)rig.root.enabled=false
                continue
            }
            val rig=shelf[i] ?: SantaHatRig(0,stage,true).also{
                it.root.setName("shelf_hat_${i+1}")
                stage.addChild(it.root)
                it.motion=motion
                shelf[i]=it
            }
            shelfFrame[SimFrame.OUT_WINTER_IDS]=(i+1).toFloat()
            out.copyInto(shelfFrame,dest,b,b+8)
            rig.updateFromSim(shelfFrame,loader,post,noTarget,viewer)
            if(rig.root.selfEnabled)used=used or (1 shl i)
        }
        return used
    }
    private var closed=false
    private val holder=GiftPose()
    var active=true; private set

    private fun rows(arr:JSONArray, cols:Int) = Array(arr.length()) { i ->
        val row=arr.getJSONArray(i)
        require(row.length()==cols)
        FloatArray(cols){ row.getDouble(it).toFloat() }
    }

    fun load(assets:AssetManager, loader:StageLoad) {
        loader.prepare(create={
            runCatching {
                fun read(file:String) = assets.open("opening/$file.json").bufferedReader().use { it.readText() }
                val j=JSONObject(read("drop"))
                val track=GiftDrop(j.getDouble("fps").toFloat(),j.getInt("impact"),j.getInt("settled"),
                    j.getDouble("rim").toFloat(),j.getDouble("inside").toFloat(),
                    rows(j.getJSONArray("body"),7),rows(j.getJSONArray("lid"),7))
                val dims=rows(JSONArray(read("docks")),4)
                require(dims.size==18 && dims.all { it[3]>.01f })
                val baked=JSONObject(read("pile"))
                require(baked.getDouble("fps").toFloat()==track.fps)
                val frames=baked.getJSONArray("frames")
                val fit=assets.open("winter/catalogue.json").bufferedReader().use {
                    JSONObject(it.readText()).getJSONArray("hats")
                }
                val poses=Array(frames.length()) { rows(frames.getJSONArray(it),10) }
                val sizes=FloatArray(18) { i ->
                    if (i<12) fit.getJSONObject(i).getJSONArray("fit").getDouble(3).toFloat()/dims[i][3]
                    else {
                        val a=poses.last()[i]
                        Math.cbrt((a[7]*a[8]*a[9]).toDouble()).toFloat()
                    }
                }
                val tray=baked.optJSONArray("trayY")
                val elevations=FloatArray(poses.size) { tray?.getDouble(it)?.toFloat() ?: 0f }
                val pile=GiftPile(poses,sizes,rows(JSONArray(read("exit")),54),elevations)
                GiftFlight(track,pile,leftDeck=true) to dims
            }.onFailure { Log.e(TAG,"Opening metadata unavailable",it) }.getOrNull()
        },attach={ data ->
            if (!closed) { if (active) flight=data?.first; geometry=data?.second }
        })
        for (i in visuals.indices) {
            val path=when(i){18->"body";19->"lid";20->"tray";else->"mini/$i"}
            loader.prepare(create={
                runCatching { Entity.load("asset://opening/$path.glb") }
                    .onFailure { Log.e(TAG,"Opening asset $path",it) }.getOrNull()
            },attach={ model ->
                if (model!=null) {
                    if (closed || (!active && i>=18)) model.destroy()
                    else {
                        val v=Visual(model,"opening_gift_$i")
                        stage.addChild(v.root)
                        visuals[i]=v
                    }
                }
            })
        }
    }

    /** Invert the centering and scale baked by 02, in the live rotation of each hanger. */
    private fun dock(poses:Array<GiftPose>, id:Int, x:Float,y:Float,z:Float,
                     qx:Float,qy:Float,qz:Float,qw:Float,size:Float) {
        if (id !in 0..17 || size<=.001f) return
        val row=geometry!![id]
        holder.set(x,y,z,qx,qy,qz,qw,size)
        val p=poses[id]
        p.set(row[0],row[1],row[2],size=1f/row[3])
        p.parent(holder)
    }
    private fun destinations(anim:GiftFlight, out:FloatArray) {
        catalogue(anim.docks,out,0)
        for (i in 0 until SimFrame.HAT_COUNT) {
            val b=SimFrame.hatBase(i)
            if (out[b].toInt()!=SimFrame.HAT_FLOATING || out[b+1]<.5f) continue
            dock(anim.docks,SimFrame.winterId(out,i)-1,out[b+3],out[b+4],out[b+5],
                out[b+6],out[b+7],out[b+8],out[b+9],out[b+10])
        }
        for (i in 0 until SimFrame.SNOWBALL_COUNT) {
            val b=SimFrame.snowballBase(i)
            if (out[b].toInt()!=SimFrame.SNOW_FLOATING) continue
            val id=SimFrame.propId(out,i)
            val q=SimFrame.propRotation(out,i)
            dock(anim.docks,12+id,out[b+2],out[b+3],out[b+4],q.x,q.y,q.z,q.w,
                out[b+8]/(if (id==0) .0504f else .059f))
        }
    }

    private fun catalogue(poses:Array<GiftPose>, out:FloatArray, claimed:Int) {
        for (i in poses.indices) {
            val b=SimFrame.OUTPUT_SIZE+8*i
            poses[i].scale=0f
            if (out.size<SimFrame.DISPLAY_SIZE || (claimed and (1 shl i))!=0) continue
            dock(poses,i,out[b],out[b+1],out[b+2],out[b+3],out[b+4],out[b+5],out[b+6],out[b+7])
        }
    }

    // Transfer ownership only when the corresponding full-detail mesh really draws.
    // Held and flying items vacate their places until the simulator replenishes them.
    fun showCatalogue(out:FloatArray, hats:Array<SantaHatRig>, readyProps:Int, loader:StageLoad, post:Boolean, viewer:Vector3) {
        if (active || closed || geometry==null || out[SimFrame.OUT_CALIBRATED]<.5f) return
        var claimed=0
        for (i in hats.indices) {
            val id=SimFrame.winterId(out,i)-1
            if (id !in 0..11) continue
            val b=SimFrame.hatBase(i)
            when(out[b].toInt()) {
                SimFrame.HAT_HELD,SimFrame.HAT_FLYING -> claimed=claimed or (1 shl id)
                SimFrame.HAT_FLOATING -> if (hats[i].root.selfEnabled &&
                    hats[i].renderedMesh==SimFrame.meshId(out,i)) claimed=claimed or (1 shl id)
            }
        }
        for (i in 0 until SimFrame.SNOWBALL_COUNT) {
            val id=SimFrame.propId(out,i)
            if (id !in 0..5 || readyProps and (1 shl id)==0) continue
            val b=SimFrame.snowballBase(i)
            when(out[b].toInt()) {
                SimFrame.SNOW_FLOATING,SimFrame.SNOW_HELD,SimFrame.SNOW_FLYING ->
                    claimed=claimed or (1 shl (12+id))
            }
        }
        claimed=claimed or ((readyProps and 63) shl 12)
        claimed=showShelf(out,claimed,hats[0].motion,loader,post,viewer)
        catalogue(display,out,claimed)
        for (i in display.indices) visuals[i]?.show(display[i])
    }

    fun step(out: FloatArray, head:Vector3, rot:Quat, fx:VolumeFx): Boolean {
        if (!active) {
            if (retire<visuals.size) release(retire++)
            return false
        }
        val anim=flight
        if (anim==null || geometry==null || visuals.any { it==null }) {
            Log.w(TAG,"Opening assets incomplete, continuing with the live rings")
            finish()
            return false
        }
        if (out[SimFrame.OUT_CALIBRATED]<.5f) return true
        val t=out[SimFrame.OUT_CLOCK]
        val dt=if(last<0f) 0f else t-last
        last=t
        if (anim.launchAge>=0f) destinations(anim,out)
        anim.advance(dt,head.x,head.y,head.z,SimFrame.forwardX(rot),SimFrame.forwardY(rot),
            SimFrame.forwardZ(rot), out[SimFrame.OUT_FLOOR_Y],
            out[SimFrame.OUT_EVENT].toInt()==SimFrame.EVT_RECENTERED)
        if (anim.done) {
            Log.i(TAG,"Opening complete, ring handoff at $t")
            finish()
            return false
        }
        if (!anim.started) return true
        visuals[18]!!.show(anim.body)
        visuals[19]!!.show(anim.lid)
        visuals[20]!!.show(anim.tray)
        for (i in anim.items.indices) visuals[i]!!.show(anim.items[i])
        fx.opening(anim.sinceImpact,anim.body.x,anim.floor,anim.body.z,anim.rim)
        return true
    }

    fun finish() {
        if (!active) return
        active=false
        for (v in visuals) v?.root?.enabled=false
        flight=null
    }
    private fun release(i:Int) {
        visuals[i]?.root?.destroy()
        visuals[i]=null
    }
    fun close() {
        closed=true
        geometry=null
        for(rig in shelf)rig?.close()
        finish()
        for (i in visuals.indices) release(i)
    }
    companion object { private const val TAG="XmasSpace" }
}
