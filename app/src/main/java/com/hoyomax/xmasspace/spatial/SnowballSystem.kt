package com.hoyomax.xmasspace.spatial

import android.util.Log
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.BlendShapeControllerComponent
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Vector3

/** Owns the original six playable models and their poses. VolumeFx owns all particles. */
internal class SnowballSystem(private val stageRoot: Entity) {

    private class BallVisual(
        val entity: Entity,
        val transform: TransformComponent,
        val model: Entity,
        val id: Int
    ) {
        var eyes: BlendShapeControllerComponent? = null
        var retryAt=0f
        var launched=0f
        var spareAsked=false
    }
    private val missSince=FloatArray(SimFrame.HAT_COUNT){-1f}
    private val worn=arrayOfNulls<BallVisual>(SimFrame.HAT_COUNT)
    private val lining=HoodLining(stageRoot)
    private lateinit var loader:StageLoad
    private var serial=0

    private val props = arrayOfNulls<BallVisual>(SimFrame.propNames.size)
    private var closed = false
    var readyMask = SimFrame.PROP_READY_MARKER
        private set
    private var lastClock = -1f
    fun flushPropPose() {
        if(closed)return
        props[4]?.let { blink(it) }
        for(v in worn)if(v?.id==4)blink(v)
    }
    private fun blink(v:BallVisual) {
        if(!v.entity.selfEnabled || lastClock<v.retryAt)return
        val cookie=v.model
        runCatching {
            if (v.eyes == null) {
                val mesh = cookie.findEntity("GingerBlink")
                if (mesh == null || mesh.components[ModelComponent::class.java] == null) {
                    v.retryAt = lastClock + .25f
                    return
                }
                if (mesh.components[BlendShapeControllerComponent::class.java] == null)
                    mesh.components.set(BlendShapeControllerComponent())
                v.eyes = mesh.components[BlendShapeControllerComponent::class.java]
            }
            v.eyes?.setBlendShapeWeights(PropBlink.sample(lastClock))
        }.onFailure {
            v.eyes = null
            v.retryAt = lastClock + 2f
            Log.w(TAG, "GingerBlink is not ready", it)
        }
    }

    private fun attachProp(id: Int, model: Entity) {
        // Keep the authored GLB root scale and pivot under a separate grasp transform.
        val root = Entity().apply { setName("xmas_prop_${id}_${serial++}") }
        val tr = TransformComponent()
        root.components.set(tr)
        root.enabled = false
        root.addChild(model)
        stageRoot.addChild(root)
        props[id] = BallVisual(root, root.components[TransformComponent::class.java] ?: tr, model, id)
        readyMask = readyMask or (1 shl id)
    }

    fun attachMeshes(load: StageLoad) {
        loader=load
        lining.attach(load)
        // Keep the procedural fallback only for a missing snowball GLB.
        for (id in props.indices) requestProp(id)
    }

    private val requested=BooleanArray(SimFrame.propNames.size)
    private fun requestProp(id:Int) {
            if(requested[id])return
            requested[id]=true
            val load=loader
            val uri = SimFrame.propUri(id)
            load.prepare(
                create = {
                    runCatching { Entity.load(uri) }
                        .onFailure { Log.e(TAG, "Cannot load $uri", it) }.getOrNull()
                },
                attach = { model ->
                    requested[id]=false
                    if (closed || props[id]!=null) model?.destroy()
                    else if (model != null) {
                        load.lightGift(model)
                        attachProp(id, model)
                    } else if (id == 0 && !closed) {
                        load.mesh("xmas_procedural_snowball", {
                            ProceduralMeshes.createSnowballClump("xmas_procedural_snowball",
                                radius = .0504f, roughAmp = .028f, stacks = 32, slices = 48)
                        }) { mesh -> if (!closed) attachProp(id, ModelEntity(mesh,
                            ProceduralMeshes.snowPbrMaterial(Color4(.98f,.99f,1f,1f),opacity=1f,translucent=false))) }
                    }
                }
            )
    }

    // Keep the already loaded object from the moment of firing. Refill the
    // shelf asynchronously, with a separate blink controller for each copy.
    private fun wear(out:FloatArray,targets:Array<TrackedHead?>):Int {
        var drawn=0
        for(i in worn.indices) {
            val b=SimFrame.hatBase(i)
            val state=out[b].toInt()
            val miss=state==SimFrame.HAT_BURST
            if(!miss)missSince[i]=-1f else if(missSince[i]<0f)missSince[i]=lastClock
            val pop=if(miss)HeadCover.releaseScale(lastClock-missSince[i]) else 1f
            val id=if((miss && pop>0f) || state==SimFrame.HAT_FLYING || state==SimFrame.HAT_WORN) SimFrame.hoodProp(out,i) else 0
            val previous=worn[i]
            if(previous!=null && previous.id!=id) {
                previous.entity.enabled=false
                if(props[previous.id]==null) {
                    props[previous.id]=previous
                    readyMask=readyMask or (1 shl previous.id)
                } else previous.entity.destroy()
                worn[i]=null
            }
            val fit=HeadCover.forProp(id) ?: continue
            val visual=worn[i] ?: (props[id] ?: continue).also {
                worn[i]=it
                it.launched=lastClock
                it.spareAsked=false
                props[id]=null
                readyMask=readyMask and (1 shl id).inv()
            }
            // Do not decode another model in the middle of the shot. The same
            // visual is returned on a miss. Only a seated hood needs a spare.
            if(state==SimFrame.HAT_WORN && props[id]==null && !visual.spareAsked) {
                visual.spareAsked=true
                requestProp(id)
            }
            if(out[b+1]<.5f || pop<=0f) {
                if(visual.entity.selfEnabled)visual.entity.enabled=false
                continue
            }
            val seated=state==SimFrame.HAT_WORN
            val target=if(seated)targets.getOrNull(out[b+2].toInt())?.takeIf { it.valid && it.inFrame } else null
            val u=if(seated)1f else HeadCover.blend(lastClock-visual.launched)
            val sc=(target?.headScale ?: out[b+10])*pop
            val q=target?.rotation ?: Quat(out[b+6],out[b+7],out[b+8],out[b+9])
            val d=rotateWinter(q,Vector3(fit.x*u*sc,fit.y*u*sc,fit.z*u*sc))
            val p=target?.position
            visual.transform.setPosition(Vector3((p?.x ?: out[b+3])+d.x,(p?.y ?: out[b+4])+d.y,(p?.z ?: out[b+5])+d.z))
            visual.transform.setQuaternion(q)
            visual.transform.setScaleVector(Vector3(sc*(1f+(fit.sx-1f)*u),sc*(1f+(fit.sy-1f)*u),sc*(1f+(fit.sz-1f)*u)))
            if(!visual.entity.selfEnabled)visual.entity.enabled=true
            if(!miss)drawn=drawn or (1 shl i)
        }
        return drawn
    }

    fun stepFromSim(output: FloatArray,targets:Array<TrackedHead?>,hats:Array<SantaHatRig>) {
        if (closed) return
        lastClock = output[SimFrame.OUT_CLOCK]
        var shown = 0
        val drawn=wear(output,targets)
        lining.step(output,targets,hats,drawn)
        for (i in 0 until SimFrame.SNOWBALL_COUNT) {
            val id = SimFrame.propId(output, i)
            val bv = props.getOrNull(id) ?: continue
            val sb = SimFrame.snowballBase(i)
            val state = output[sb + 0].toInt()
            val showBall = (state == SimFrame.SNOW_FLYING || state == SimFrame.SNOW_HELD || state == SimFrame.SNOW_FLOATING)
            if (showBall && output[sb + 8] > .0001f) {
                shown = shown or (1 shl id)

                if (!bv.entity.selfEnabled) bv.entity.enabled = true
                val px = output[sb + 2]
                val py = output[sb + 3]
                val pz = output[sb + 4]
                val rad = output[sb + 8]
                bv.transform.setPosition(Vector3(px, py, pz))
                bv.transform.setQuaternion(SimFrame.propRotation(output, i))
                val sc = rad / (if (id == 0) .0504f else .059f)
                bv.transform.setScaleVector(Vector3(sc, sc, sc))
            }
        }

        // All six authored models are already resident. The four native slots only
        // limit simultaneous projectiles, not what may be shown on the shelf.
        for (id in props.indices) {
            val visual = props[id] ?: continue
            val b=SimFrame.OUTPUT_SIZE+8*(12+id)
            if(shown and (1 shl id)==0 && output.size>=SimFrame.DISPLAY_SIZE && output[b+7]>.001f) {
                val size=output[b+7]
                visual.transform.setPosition(Vector3(output[b],output[b+1],output[b+2]))
                visual.transform.setQuaternion(Quat(output[b+3],output[b+4],output[b+5],output[b+6]))
                visual.transform.setScaleVector(Vector3(size,size,size))
                if (!visual.entity.selfEnabled) visual.entity.enabled=true
                shown=shown or (1 shl id)

            }
            if (shown and (1 shl id) == 0 && visual.entity.selfEnabled) visual.entity.enabled = false
        }
    }

    fun close() {
        closed = true
        lining.close()
        for(v in worn)v?.entity?.destroy()
        worn.fill(null)
        readyMask = SimFrame.PROP_READY_MARKER
        for (b in props) b?.entity?.removeFromParent()
        props.fill(null)
    }

    private companion object { const val TAG = "XmasSpace" }
}
