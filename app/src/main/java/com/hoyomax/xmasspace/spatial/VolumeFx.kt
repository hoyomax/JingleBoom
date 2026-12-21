package com.hoyomax.xmasspace.spatial

import android.content.res.AssetManager
import android.util.Log
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.animation.AnimationPlaybackController
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.*

/** Scene-thread owner. Effects are keyed by simulation slot, never by the one-event mailbox. */
internal class VolumeFx(private val stageRoot: Entity, private val assets: AssetManager) {
    var audio:StageAudio?=null
    private val positions=Array(SimFrame.HAT_COUNT){GiftPose()}
    private val chimes=IntArray(SimFrame.HAT_COUNT)
    private val world = VolumeWorld()
    private val opaque = VolumeSurface(world.solid, false)
    private val light = VolumeSurface(world.light, true, cones=true)
    private val flight = VolumeSurface(world.flight, true)
    private val instances = Array(18) { ArrayList<Actor>(2) }
    private var loader: StageLoad? = null
    private val previous=IntArray(SimFrame.HAT_COUNT){-1}
    private val pending = IntArray(18)
    private val demand = IntArray(18)
    private val unavailable = BooleanArray(18)
    private val playing = arrayOfNulls<Actor>(world.lanes.size)
    private var closed = false
    private var attached = false
    private var last = -1f
    private var openingAge = -1f
    private var openingX = 0f
    private var openingY = 0f
    private var openingZ = 0f
    private var openingRim = 0f
    private var drewOpening = false
    private val legacy = intArrayOf(11,3,1,2,10,6,7,9,8)
    private val bank = Entity().apply { setName("volume04_bank") }
    var enabled = true
        set(value) {
            if (value == field || closed) return
            field = value
            clear()
            bank.enabled = value
        }

    private class Actor(val entity: Entity, val root: Entity, val tr: TransformComponent) {
        var player: AnimationPlaybackController? = null
        var used = false
        var previousScale = -1f
        var previousYaw = Float.NaN
        var px=Float.NaN;var py=0f;var pz=0f
        fun stop() {
            if (!used) return
            used = false
            root.enabled = false
            player?.let { it.stop(); it.close() }
            player = null
        }
    }

    fun attachMeshes(load: StageLoad) {
        check(!closed && !attached)
        attached = true
        stageRoot.addChild(bank)
        bank.enabled = enabled
        opaque.attach(bank, load)
        light.attach(bank, load)
        flight.attach(bank, load)
        load.prepare(create = {
            assets.open("volume04/heights.bin").use { it.readBytes() }
        }, attach = { data ->
            if (!closed) ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer().get(world.heights)
        })
        // StageLoad runs GLB decoding on IO workers. Only ready entities enter the bank.
        loader = load
        // All wearable titles are ready before the first shot. Only snow has no title.
        for (key in 0..17) if(key!=12) request(key)
    }

    // A clone of a currently playing skin can share its pose on the headset.
    // Decode a separate animator for each simultaneous copy, starting in flight.
    private fun request(key: Int) {
        val load = loader ?: return
        if (unavailable[key]) return
        pending[key]++
        load.prepare(create = {
            runCatching { Entity.load("asset://volume04/$key.glb") }
                .onFailure { Log.e(TAG,"Volume04 asset $key",it) }.getOrNull()
        }, attach = { model ->
            pending[key]--
            if (model != null) {
                if (closed) model.destroy() else register(key,model)
            } else unavailable[key] = true
        })
    }

    private fun register(key: Int, model: Entity): Actor {
        val root = Entity()
        root.setName("volume04_${key}_${instances[key].size}")
        root.enabled = false
        val tr = TransformComponent()
        root.components.set(tr)
        root.addChild(model)
        bank.addChild(root)
        val actor = Actor(model,root,root.components[TransformComponent::class.java] ?: tr)
        instances[key].add(actor)
        return actor
    }

    private fun release(i: Int) {
        playing[i]?.stop()
        playing[i] = null
    }

    private fun act(i: Int, key: Int, eye: Vector3) {
        val lane = world.lanes[i]
        if (!lane.active || lane.fresh) release(i)
        if (!lane.active) return
        val pool = instances[key]
        if (pool.isEmpty() || !lane.mayPlay) return
        val current = playing[i]
        val a = current ?: pool.firstOrNull { !it.used } ?: return
        val yaw = atan2(eye.x-lane.x,eye.z-lane.z)
        if (current == null || lane.hat) {
            // Keep the animated type above the actual style crest, including the
            // silhouette of the near edge when seen from below. Leave throws
            // and prop impacts at their independent simulation positions.
            val y=lane.y+world.titleLift(lane)
            // Skip only exact duplicates. Always refresh a reused actor's
            // sound anchor and never quantise movement of a live wearer.
            if(current==null || a.px!=lane.x || a.py!=y || a.pz!=lane.z) {
                a.px=lane.x;a.py=y;a.pz=lane.z
                a.tr.setPosition(Vector3(lane.x,y,lane.z))
                positions[i].set(lane.x,y,lane.z)
            }
            if (current == null || abs(yaw-a.previousYaw)>.003f) {
                a.tr.setQuaternion(Quat(0f,sin(.5f*yaw),0f,cos(.5f*yaw)))
                a.previousYaw = yaw
            }
            val s = lane.size
            if (abs(a.previousScale-s)>.001f) {
                a.tr.setScaleVector(Vector3(s,s,s))
                a.previousScale = s
            }
        }
        if (current == null) {
            playing[i] = a
            a.used = true
            a.root.enabled = true
            runCatching {
                val animation = a.entity.getAnimationResources().firstOrNull()
                    ?: error("missing animation for $key")
                a.player = checkNotNull(a.entity.playAnimation(animation)) { "player not ready for $key" }
                Log.i(TAG,"Salute playback clip=$key ok=${a.player!=null} ageMs=${(lane.age*1000).toInt()}")
                if (lane.age>.05f) a.player?.setTime(lane.age)
                if (a.player!=null && lane.openWish(key)) {
                    audio?.stopSfx(chimes[i])
                    chimes[i]=audio?.playSfx("gift_wish",positions[i],1f) ?: 0
                }
            }.onFailure {
                release(i)
                // A newly decoded skin can need another render frame before
                // playback is available. Retry with bounded backoff, once per wish.
                lane.retryPlayback()
                Log.e(TAG,"Volume04 animation $key",it)
            }
        }
    }

    /** Call immediately before stepFromSim. A request lasts exactly one stage frame. */
    fun opening(elapsed: Float, x: Float, y: Float, z: Float, rim: Float) {
        if (closed || !enabled) return
        openingAge = elapsed
        openingX = x
        openingY = y
        openingZ = z
        openingRim = rim
    }

    fun stepFromSim(output: FloatArray, playerHeadPos: Vector3, targets: Array<TrackedHead?>? = null) {
        val age = openingAge
        openingAge = -1f
        if (!enabled || closed || !attached) return
        val now = output[SimFrame.OUT_CLOCK]
        val drawGift = age in 0f..1.8f
        // The basket has its own clock. Rebuild once more to clear its last
        // vertices when opening() stops, even if the simulation is paused.
        if (!now.isFinite() || (now == last && !drawGift && !drewOpening)) return
        if (now < last) clear()
        val first = last < 0f
        last = now
        demand.fill(0)
        world.atlasReady = flight.ready
        world.begin(now,playerHeadPos.x,playerHeadPos.y,playerHeadPos.z,output[SimFrame.OUT_FLOOR_Y])
        for (i in 0 until SimFrame.HAT_COUNT) {
            val off = SimFrame.hatBase(i)
            val cover=HeadCover.read(output,i)
            val state = output[off].toInt()
            val flying = state==SimFrame.HAT_FLYING
            val landed = world.isWorn(state)
            // Promoted gifts borrow a trail but carry their own gold-letter animation.
            val key = cover?.effect ?: ((SimFrame.winterId(output,i).takeIf { it>0 } ?: legacy[SimFrame.hatStyle(output,i)])-1)
            val head = if (state==SimFrame.HAT_WORN) targets?.getOrNull(output[off+2].toInt())
                ?.takeIf { it.valid && it.inFrame } else null
            world.advance(i,key,flying,landed,
                state==SimFrame.HAT_HELD,output[off+1]>.5f && output[off+10]>.001f,
                head?.position?.x ?: output[off+3],head?.position?.y ?: output[off+4],
                head?.position?.z ?: output[off+5],head?.headScale ?: output[off+10],first)
            val lane = world.lanes[i]
            lane.crest=cover?.crest ?: 0f
            val clip = cover?.key ?: key
            // Only a confirmed wearer can create a salute. A cancelled shot
            // cannot create an impact lane, a title, or a wish sound.
            if(state==SimFrame.HAT_BURST && previous[i]!=state)Log.i(TAG,"Wear lost slot=$i clip=$clip")
            if(flying && previous[i]!=state){
                Log.i(TAG,"Wear flight slot=$i clip=$clip head=${output[off+2].toInt()}")
                // A failed preload must not disable this title for the session.
                // Re-arm once per new flight, never once per render frame.
                if(unavailable[clip] && pending[clip]==0) unavailable[clip]=false
            }
            previous[i]=state
            if (lane.fresh) Log.i(TAG,"Salute slot=$i clip=$clip trail=$key worn=${state==SimFrame.HAT_WORN} ready=${instances[clip].isNotEmpty()}")
            if ((lane.flying || lane.active) && ++demand[clip] > instances[clip].size + pending[clip])
                request(clip)
            act(i,clip,playerHeadPos)
        }
        for (j in 0 until SimFrame.SNOWBALL_COUNT) {
            val i = j + SimFrame.HAT_COUNT
            val off = SimFrame.snowballBase(j)
            val id = SimFrame.propId(output,j)
            val state = output[off].toInt()
            world.advance(i,id.coerceIn(0,5)+12,state==SimFrame.SNOW_FLYING,state==SimFrame.SNOW_IMPACTED,
                false,id==0 && state!=SimFrame.SNOW_INACTIVE,
                output[off+2],output[off+3],output[off+4],1f,first)
        }
        world.finish()
        if (drawGift) world.drawOpening(age,openingX,openingY,openingZ,openingRim)
        drewOpening = drawGift
        opaque.submit()
        light.submit()
        flight.submit()
    }

    private fun clear() {
        last = -1f
        openingAge = -1f
        drewOpening = false
        for (i in playing.indices) release(i)
        for(i in chimes.indices) {
            audio?.stopSfx(chimes[i])
            chimes[i]=0
        }
        world.clear()
        opaque.hide()
        light.hide()
        flight.hide()
    }

    fun close() {
        if (closed) return
        closed = true
        loader = null
        clear()
        audio=null
        bank.destroy()
        opaque.close()
        light.close()
        flight.close()
        for (pool in instances) pool.clear()
    }

    private companion object { const val TAG = "XmasSpace" }
}
