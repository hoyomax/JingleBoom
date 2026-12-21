package com.hoyomax.xmasspace.spatial

import android.util.Log
import com.pico.spatial.core.ecs.BlendShapeControllerComponent
import com.pico.spatial.core.ecs.DrawOrderGroup
import com.pico.spatial.core.ecs.DrawOrderGroupComponent
import com.pico.spatial.core.ecs.CollisionComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.InteractableComponent
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.OpacityControllerComponent
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.PhysicallyBasedMaterial
import com.pico.spatial.core.ecs.resource.PhysicsMaterialResource
import com.pico.spatial.core.ecs.resource.ShapeResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Transform
import com.pico.spatial.core.math.Vector3
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

/** Shared procedural meshes & unlit gold materials for the Star Beanie's custom 3D Golden Starlight Halo VFX. */
internal class StarHaloSharedAssets(
    val centerStarMesh: MeshResource,
    val haloRingMesh: MeshResource,
    val charmStarMesh: MeshResource,
    val threadMesh: MeshResource,
    val brightGoldMat: UnlitMaterial,
    val warmGoldMat: UnlitMaterial,
    val starCoreMat: UnlitMaterial
)

/**
 * Wraps one pooled Blessing Hat slot (`hatIndex` 0..5) supporting all 9 rigged styles:
 * - Lazy-loads and caches up to 9 `.glb` models per slot (only the active style is enabled -> 1 draw call!)
 * - Drives per-frame 12-bone C++17 material-predicted soft-body transforms cleanly at `PostSystemUpdate`
 * - Attaches our custom real-time 3D Golden Starlight Halo + 6 twinkling dangling wish-star charms
 *   to `STYLE_STAR_BEANIE` (`hat_06_star_beanie.glb`, pure beanie body without baked VFX).
 */
internal class SantaHatRig(val hatIndex: Int, stageRoot: Entity, private val rackOnly:Boolean=false) {
    var motion: WinterMotion? = null
    private val reaction = HandReaction()
    val hand = HandContact(hatIndex)
    val renderedMesh get() = activeStyleId
    private val winter = WinterClock()
    private val spring = GiftSpring()
    private var disposed = false
    private var blinkStep = -1
    private var frameTime = 0f
    val root: Entity = Entity().apply {
        setName("santa_hat_root_$hatIndex")
        components.set(TransformComponent())
    }
    private val effects = WinterFx(root,stageRoot,hatIndex)
    private val rootTransform: TransformComponent =
        root.components[TransformComponent::class.java] ?: TransformComponent().also { root.components.set(it) }

    // A transparent depth writer masks the far wall of the brim in the real wearer's silhouette.
    private val drawGroup = DrawOrderGroup.create()
    private var headDepth: ModelEntity? = null
    private var maskSurface: UnlitMaterial? = null
    private var showingMask = false
    private var depthTransform = TransformComponent()

    private fun headDepthMask(): ModelEntity {
        headDepth?.let { return it }
        // Keep depth coverage above the renderer alpha discard threshold.
        val material = ProceduralMeshes.translucentUnlitMaterial(Color4(0f,0f,0f,1f),.008f)
        maskSurface = material
        material.setOpacityThreshold(0f)
        material.setDepthWrite(true)
        material.setDepthTest(true)
        Log.i(TAG,"Mask init write=${material.getDepthWrite()} test=${material.getDepthTest()}")
        val proxy = HeadOccluder.mesh("xmas_head_proxy_$hatIndex")
        return ModelEntity(proxy, material).apply {
            setName("xmas_head_depth_$hatIndex")
            // Validated on Space Pro with an upward view of the same brim:
            // mask order 0, skinned hat order 1. Reversing them exposes the underside.
            components.set(DrawOrderGroupComponent(drawGroup, 0))
            components.set(depthTransform)
            depthTransform = components[TransformComponent::class.java] ?: depthTransform
            root.addChild(this)
            headDepth = this
        }
    }

    private class StyleModel(
        val styleId: Int,
        val entity: Entity,
        val binding: HatSkeletonBinding
    ) {
        var material: PhysicallyBasedMaterial? = null
        var eyes: BlendShapeControllerComponent? = null
        var mesh:Entity?=null
        var ordered=false
    }

    private val styleSlots = arrayOfNulls<StyleModel>(SimFrame.MESH_COUNT)
    private var loadingMask: Int = 0
    private var activeStyleId: Int = -1
    private var colliderAttached: Boolean = false

    // Custom real-time 3D Golden Starlight Wish Halo VFX for STYLE_STAR_BEANIE (6)
    private var haloRoot: Entity? = null
    private var haloRootTr: TransformComponent? = null
    private var haloCenterTr: TransformComponent? = null
    private var haloRingTr: TransformComponent? = null
    private val charmStarTrs = ArrayList<TransformComponent>(CHARM_COUNT)
    private val charmThreadTrs = ArrayList<TransformComponent>(CHARM_COUNT)

    private var a11yComponent: com.pico.spatial.core.ecs.AccessibilityComponent? = null
    private var lastA11yKey: Int = Int.MIN_VALUE
    private var hasPendingPose: Boolean = false

    fun bindAccessibility(comp: com.pico.spatial.core.ecs.AccessibilityComponent) {
        a11yComponent = comp
        lastA11yKey = Int.MIN_VALUE
    }

    fun attachStarHalo(assets: StarHaloSharedAssets) {
        if (haloRoot != null) return
        val hRoot = Entity().apply { setName("xmas_star_halo_root_$hatIndex") }
        val hTr = TransformComponent()
        hRoot.components.set(hTr)

        // Radiant 8-point Golden North Star centerpiece + inner white-gold twinkle core
        val centerEnt = Entity().apply { setName("xmas_star_halo_center_$hatIndex") }
        val centerTr = TransformComponent()
        centerEnt.components.set(centerTr)
        centerEnt.addChild(ModelEntity(assets.centerStarMesh, assets.brightGoldMat).apply {
            setName("xmas_star_halo_center_m_$hatIndex")
        })
        centerEnt.addChild(ModelEntity(assets.charmStarMesh, assets.starCoreMat).apply {
            setName("xmas_star_halo_core_m_$hatIndex")
            components.set(TransformComponent().apply { setScaleVector(Vector3(1.1f, 1.1f, 1.1f)) })
        })
        hRoot.addChild(centerEnt)

        // Delicate tilted Golden Starlight Filigree Halo Ring encircling the crown
        val ringEnt = Entity().apply { setName("xmas_star_halo_ring_$hatIndex") }
        val ringTr = TransformComponent()
        ringEnt.components.set(ringTr)
        ringEnt.addChild(ModelEntity(assets.haloRingMesh, assets.warmGoldMat).apply {
            setName("xmas_star_halo_ring_m_$hatIndex")
        })
        hRoot.addChild(ringEnt)

        // 6 dainty dangling 4-point Golden Wish-Star Charms suspended beneath the halo ring
        for (k in 0 until CHARM_COUNT) {
            val threadEnt = Entity().apply { setName("xmas_star_halo_thread_${hatIndex}_$k") }
            val threadTr = TransformComponent()
            threadEnt.components.set(threadTr)
            threadEnt.addChild(ModelEntity(assets.threadMesh, assets.warmGoldMat).apply {
                setName("xmas_star_halo_thread_m_${hatIndex}_$k")
            })
            hRoot.addChild(threadEnt)
            charmThreadTrs.add(threadTr)

            val charmEnt = Entity().apply { setName("xmas_star_halo_charm_${hatIndex}_$k") }
            val charmTr = TransformComponent()
            charmEnt.components.set(charmTr)
            charmEnt.addChild(ModelEntity(assets.charmStarMesh, if (k % 2 == 0) assets.brightGoldMat else assets.starCoreMat).apply {
                setName("xmas_star_halo_charm_m_${hatIndex}_$k")
            })
            hRoot.addChild(charmEnt)
            charmStarTrs.add(charmTr)
        }

        hRoot.enabled = false
        root.addChild(hRoot)
        haloRoot = hRoot
        haloRootTr = hTr
        haloCenterTr = centerTr
        haloRingTr = ringTr
    }

    /** Zero-allocation per-frame A11y state sync: only formats a String when state/style/color/focus changes. */
    fun syncAccessibility(focusedHat: Int, output: FloatArray) {
        val base = SimFrame.hatBase(hatIndex)
        val state = output[base + 0].toInt()
        val vis = if (output[base + 1] > 0.5f) 1 else 0
        val colorId = SimFrame.hatColor(output, hatIndex)
        val styleId = SimFrame.meshId(output, hatIndex)
        val isFocused = if (hatIndex == focusedHat) 1 else 0
        val key = (isFocused shl 16) or (vis shl 15) or ((styleId and 0x1F) shl 10) or ((state and 0xF) shl 4) or (colorId and 0xF)
        if (key == lastA11yKey) return
        lastA11yKey = key
        val comp = a11yComponent ?: return
        val styleZh = SimFrame.wearableName(output, hatIndex)
        val colorZh = if (styleId == SimFrame.STYLE_SANTA) "·${SimFrame.COLOR_NAMES_ZH.getOrElse(colorId) { "圣诞红" }}" else ""
        val stateZh = when {
            vis == 0 || state == SimFrame.HAT_HIDDEN -> "隐藏"
            state == SimFrame.HAT_HELD -> "双指捏持中"
            state == SimFrame.HAT_FLYING -> "魔法飞行中"
            state == SimFrame.HAT_WORN -> "人物佩戴中"
            else -> "空中漂浮"
        }
        comp.value = if (isFocused != 0) "正在注视(眼球盯着) | $styleZh$colorZh | $stateZh" else "$styleZh$colorZh | $stateZh"
    }

    fun attachLoadedStyle(styleId: Int, loaded: Entity) {
        if (disposed || styleId !in 0 until SimFrame.MESH_COUNT) { loaded.destroy(); return }
        loadingMask = loadingMask and (1 shl styleId).inv()
        loaded.setName("hat_slot_${hatIndex}_style_$styleId")
        loaded.enabled = (styleId == activeStyleId)
        root.addChild(loaded)

        if (!rackOnly && !colliderAttached) {
            root.components.set(
                CollisionComponent(
                    collisionShape = listOf(ShapeResource.createSphere(0.15f)),
                    physicsMaterial = PhysicsMaterialResource()
                )
            )
            root.components.set(InteractableComponent())
            colliderAttached = true
        }

        val binding = HatSkeletonBinding(hatIndex, styleId, loaded) { skinnedMesh ->
            lighting?.lightGift(skinnedMesh)
            val component = skinnedMesh.components[ModelComponent::class.java]
            styleSlots[styleId]?.let { slot ->
                slot.mesh=skinnedMesh
                slot.ordered=false
                slot.material = component?.materials?.firstOrNull() as? PhysicallyBasedMaterial
                if (styleId in SimFrame.STYLE_COUNT until SimFrame.MESH_COUNT-1) {
                    runCatching {
                    val eye = skinnedMesh.components[BlendShapeControllerComponent::class.java]
                    if (eye == null) skinnedMesh.components.set(BlendShapeControllerComponent())
                    slot.eyes = skinnedMesh.components[BlendShapeControllerComponent::class.java]
                    }.onFailure { Log.w("XmasSpace", "Eye controller unavailable on mesh $styleId",it) }
                }
            }
        }
        styleSlots[styleId] = StyleModel(styleId, loaded, binding)
        Log.i(TAG, "Hat[$hatIndex] style $styleId loaded, waiting for active mesh")
    }

    private var lighting:StageLoad?=null
    fun requestStyleLoadIfNeeded(styleId: Int, loader: StageLoad) {
        lighting=loader
        if (disposed || styleId !in 0 until SimFrame.MESH_COUNT) return
        if (styleSlots[styleId] != null) return
        val bit = 1 shl styleId
        if ((loadingMask and bit) != 0) return
        loadingMask = loadingMask or bit
        val uri = SimFrame.meshUri(styleId)
        loader.prepare(
            create = {
                runCatching { Entity.load(uri) }
                    .onFailure { Log.e(TAG, "Failed to load $uri", it) }
                    .getOrNull()
            },
            attach = { loaded ->
                if (loaded != null) {
                    if(!disposed)loader.lightGift(loaded)
                    attachLoadedStyle(styleId, loaded)
                } else {
                    loadingMask = loadingMask and bit.inv()
                }
            }
        )
    }

    fun ownsEntity(target: Entity?): Boolean {
        var cur = target
        while (cur != null) {
            if (cur === root) return true
            for (slot in styleSlots) {
                if (slot != null && cur === slot.entity) return true
            }
            cur = cur.getParent()
        }
        return false
    }

    private fun updateStarHaloVfx(output: FloatArray, show: Boolean) {
        val hRoot = haloRoot ?: return
        if (hRoot.selfEnabled != show) hRoot.enabled = show
        if (!show) return

        val clock = output[SimFrame.OUT_CLOCK]
        // Read spring-lagged floating halo anchor motion from C++17 BONE_POM_POM (bone 11)!
        val pomOff = SimFrame.boneBase(hatIndex, 11)
        val lagX = output[pomOff + 3] * 0.14f
        val lagZ = -output[pomOff + 5] * 0.14f
        val hoverY = 0.232f + output[pomOff + 1] + 0.009f * sin(clock * 2.3f + hatIndex * 1.4f)

        haloRootTr?.setPosition(Vector3(lagZ * 0.35f, hoverY, lagX * 0.35f))
        haloRootTr?.setQuaternion(
            Quat(
                output[pomOff + 3] * 0.45f,
                output[pomOff + 4] * 0.35f,
                output[pomOff + 5] * 0.45f,
                1f
            )
        )

        // Radiant 8-point Golden North Star centerpiece gently orbits & breathes
        val cSpin = clock * 0.75f + hatIndex * 0.9f
        val cPulse = 0.92f + 0.14f * sin(clock * 4.2f + hatIndex)
        haloCenterTr?.setPosition(Vector3(0f, 0.012f, 0f))
        haloCenterTr?.setQuaternion(Quat(0f, sin(cSpin * 0.5f), 0f, cos(cSpin * 0.5f)))
        haloCenterTr?.setScaleVector(Vector3(cPulse, cPulse, cPulse))

        // Tilted Golden Filigree Halo Ring slowly orbits around the beanie peak
        val rSpin = -clock * 0.55f + hatIndex * 1.2f
        val tilt = 0.20f // ~11.5 deg celestial tilt matching MJ V9 concept art!
        val sx = sin(tilt * 0.5f); val cx = cos(tilt * 0.5f)
        val sy = sin(rSpin * 0.5f); val cy = cos(rSpin * 0.5f)
        haloRingTr?.setPosition(Vector3(0f, -0.010f, 0f))
        haloRingTr?.setQuaternion(Quat(sx * cy, cx * sy, -sx * sy, cx * cy))

        // 6 dainty dangling Golden Wish-Star Charms suspended below the halo ring!
        for (k in 0 until CHARM_COUNT) {
            val ang = rSpin + (2.0 * PI * k / CHARM_COUNT).toFloat()
            val rad = 0.091f
            val drop = CHARM_DROPS[k]
            val swayX = 0.010f * sin(clock * 3.1f + k * 1.7f) + lagZ * 0.25f
            val swayZ = 0.010f * cos(clock * 2.7f + k * 1.3f) + lagX * 0.25f
            val rx = cos(ang) * rad
            val rz = sin(ang) * rad
            val ringY = -0.010f + sin(ang) * rad * sin(tilt)

            // Hair-thin golden suspension filament from ring down to charm
            charmThreadTrs[k].setPosition(Vector3(rx + swayX * 0.5f, ringY - drop, rz + swayZ * 0.5f))
            charmThreadTrs[k].setScaleVector(Vector3(1f, drop, 1f))

            // Twinkling 4-point wish-star charm at filament tip
            val tw = (0.72f + 0.36f * sin(clock * 7.5f + k * 2.1f + hatIndex)).coerceAtLeast(0.35f)
            val sAng = clock * 2.4f + k * 1.1f
            charmStarTrs[k].setPosition(Vector3(rx + swayX, ringY - drop, rz + swayZ))
            charmStarTrs[k].setQuaternion(Quat(0f, sin(sAng * 0.5f), 0f, cos(sAng * 0.5f)))
            charmStarTrs[k].setScaleVector(Vector3(tw, tw, tw))
        }
    }

    /** Stage new root transform, active blessing hat style, cloth color texture (Santa), & 12-bone deltas. */
    fun updateFromSim(
        output: FloatArray,
        loader: StageLoad,
        postUpdateBound: Boolean,
        targets: Array<TrackedHead?>,
        lampViewer: Vector3 = Vector3(0f,1.55f,0f)
    ) {
        val base = SimFrame.hatBase(hatIndex)
        val desiredStyle = SimFrame.meshId(output, hatIndex)
        val requested = output[base + 1] > 0.5f && output[base].toInt()!=SimFrame.HAT_BURST &&
            SimFrame.hoodProp(output,hatIndex)==0
        if (requested && styleSlots[desiredStyle] == null) requestStyleLoadIfNeeded(desiredStyle, loader)
        // Hide a recycled hanger until the requested model is available.
        val visible = requested && styleSlots[desiredStyle] != null && output[base + 10] > .001f
        if (root.selfEnabled != visible) {
            root.enabled = visible
        }
        val phase=output[base].toInt()
        frameTime=output[SimFrame.OUT_CLOCK]
        val data=motion
        val id=SimFrame.winterId(output,hatIndex)
        if (id != winter.id || (phase==SimFrame.HAT_FLOATING && winter.state!=phase)) spring.reset()
        val wearer=targets.getOrNull(output[base+2].toInt())?.takeIf { it.valid && it.inFrame }
        winter.tick(id,phase,frameTime,wearer!=null)
        winter.handSample(hand.valid,hand.point.x,hand.point.y,hand.point.z)
        val center=data?.centers?.getOrNull(id-1)
        reaction.step(winter,hand.distance,hand.local.x-(center?.x?:0f),hand.local.y-(center?.y?:0f))
        if (!visible) {
            if (phase==SimFrame.HAT_HIDDEN || phase==SimFrame.HAT_BURST || id==12 || id!=activeStyleId-SimFrame.STYLE_COUNT+1) effects.clear()
            hasPendingPose = false
            updateStarHaloVfx(output, false)
            return
        }

        val renderStyle = desiredStyle
        if (renderStyle != activeStyleId && renderStyle in 0 until SimFrame.MESH_COUNT) {
            blinkStep = -1
            for (s in 0 until SimFrame.MESH_COUNT) {
                val sl = styleSlots[s] ?: continue
                val shouldEnable = (s == renderStyle)
                if (sl.entity.selfEnabled != shouldEnable) sl.entity.enabled = shouldEnable
                // Keep at most the current winter mesh per slot. Cached 4K sets accumulate rapidly.
                if (!shouldEnable && s>=SimFrame.STYLE_COUNT) {
                    sl.entity.destroy()
                    styleSlots[s]=null
                }
            }
            activeStyleId = renderStyle
        }

        val isWorn = phase == SimFrame.HAT_WORN
        val winterReady = id > 0 && renderStyle == desiredStyle && data != null
        val fitDy = if (isWorn) STYLE_WEAR_DY.getOrElse(renderStyle) { 0f } else 0f
        val fitSc = if (isWorn) STYLE_WEAR_SCALE.getOrElse(renderStyle) { 1f } else 1f
        // A worn visual shares the registered Stage anchor with targeting. The native simulation
        // still drives the deformation and the full airborne trajectory.
        val target = if (isWorn) wearer else null
        val cover=HeadCover.forWinter(id)
        val depthOnly=target!=null && cover==null
        if (depthOnly && headDepth == null) headDepthMask()
        if (headDepth?.selfEnabled != depthOnly) headDepth?.enabled = depthOnly
        val u=if (cover!=null && phase==SimFrame.HAT_FLYING) HeadCover.blend(winter.seconds) else winter.fitBlend
        val fit=when {
            cover!=null -> 1f+(cover.sx-1f)*u
            winterReady -> 1f + (data!!.scale[id-1]-1f)*u
            else -> fitSc
        }
        val headSize = target?.headScale ?: output[base + 10]
        val sc = headSize * fit
        val qx = target?.rotation?.x ?: output[base + 6]
        val qy = target?.rotation?.y ?: output[base + 7]
        val qz = target?.rotation?.z ?: output[base + 8]
        val qw = target?.rotation?.w ?: output[base + 9]
        val q=Quat(qx,qy,qz,qw)
        val offset = if (cover!=null) {
            Vector3(cover.x*u,cover.y*u,cover.z*u)
        } else if (winterReady) {
            val shift=data!!.offset[id-1]
            Vector3(shift.x*u,shift.y*u,shift.z*u)
        } else Vector3(0f,fitDy*fit,0f)
        if (depthOnly) {
            // Invert per-style fitting so the head, including the rear of the skull,
            // stays put through model changes and the touchdown blend.
            val inv = 1f / fit.coerceAtLeast(.1f)
            val show = android.os.SystemClock.elapsedRealtime() - probeStart in 0L..4999L
            if (show != showingMask) {
                showingMask = show
                maskSurface?.apply {
                    setBaseColor(if (show) Color4(.01f,.54f,.88f,1f) else Color4(0f,0f,0f,1f))
                    setOpacity(if (show) .34f else .008f)
                    setDepthWrite(true)
                }
            }
            depthTransform.setPosition(Vector3(-offset.x*inv, -offset.y*inv, -offset.z*inv))
            depthTransform.setScaleVector(Vector3(inv, inv, inv))
        }
        val delta = rotateWinter(q,offset)
        val posWorld = Vector3(
            (target?.position?.x ?: output[base+3]) + delta.x*headSize,
            (target?.position?.y ?: output[base+4]) + delta.y*headSize,
            (target?.position?.z ?: output[base+5]) + delta.z*headSize
        )
        rootTransform.setPosition(posWorld)
        rootTransform.setQuaternion(q)
        rootTransform.setScaleVector(if (cover==null || u<=0f) Vector3(sc,sc,sc) else
            Vector3(sc,headSize*(1f+(cover.sy-1f)*u),headSize*(1f+(cover.sz-1f)*u)))
        if (winterReady || id==0) {
            if (data!=null) effects.step(winter,frameTime,posWorld,q,sc,data,loader,lampViewer)
        } else effects.clear()
        if (id==8 && winterReady) spring.step(winter.dt,posWorld.x,posWorld.y,posWorld.z,qx,qy,qz,qw,isWorn)

        // Activate custom 3D Golden Starlight Wish Halo VFX ONLY when wearing/showing the Star Beanie!
        updateStarHaloVfx(output, renderStyle == SimFrame.STYLE_STAR_BEANIE)

        hasPendingPose = false
        val active = styleSlots.getOrNull(renderStyle) ?: return
        val prepared = active.binding.prepare()
        // Binding can discover the mesh one frame before the rig is ready.
        // Install depth ordering in that same frame, and keep it during a
        // brief tracking dropout. Recycled slots shed only our overrides.
        val ordered=HatPass.ordered(renderStyle,phase,rackOnly)
        if(ordered!=active.ordered)active.mesh?.let { mesh ->
            if(ordered) {
                mesh.components.set(OpacityControllerComponent(.998f))
                mesh.components.set(DrawOrderGroupComponent(drawGroup,1))
            } else {
                mesh.components.remove(DrawOrderGroupComponent::class.java)
                mesh.components.remove(OpacityControllerComponent::class.java)
            }
            active.ordered=ordered
        }
        val rig = prepared ?: return
        if (winterReady) hand.latch(winter,data!!.surfaces[id-1],rig)
        val restList = rig.restTransforms
        val count = restList.size

        // Scalar-inlined 12-bone update with resting-bone fast path:
        // bones with negligible physics delta reuse `rest` directly (cuts 40-70% of per-frame Transform allocations on calm/rigid hats!)
        for (j in 0 until count) {
            val rest = restList[j]
            val canon = rig.jointToCanonical[j]
            if (canon < 0) {
                rig.workingTransforms[j] = rest
                continue
            }
            if (winterReady) {
                val basePose = if (id==8 && canon!=0) spring.apply(canon,rest,rest) else data!!.pose(winter,canon,rest)
                rig.workingTransforms[j] = if (canon==0) data!!.react(winter,frameTime,reaction.fear,basePose) else basePose
                continue
            }
            val bOff = SimFrame.boneBase(hatIndex, canon)
            val dx = output[bOff + 0]
            val dyB = output[bOff + 1]
            val dz = output[bOff + 2]
            val bx = output[bOff + 3]
            val by = output[bOff + 4]
            val bz = output[bOff + 5]
            val bw = output[bOff + 6]
            if (dx * dx + dyB * dyB + dz * dz < 1e-10f && bx * bx + by * by + bz * bz < 1e-10f) {
                rig.workingTransforms[j] = rest
                continue
            }
            val rp = rest.position
            val rq = rest.quaternion
            val pos = Vector3(rp.x + dx, rp.y + dyB, rp.z + dz)
            val rot = Quat(
                rq.w * bx + rq.x * bw + rq.y * bz - rq.z * by,
                rq.w * by - rq.x * bz + rq.y * bw + rq.z * bx,
                rq.w * bz + rq.x * by - rq.y * bx + rq.z * bw,
                rq.w * bw - rq.x * bx - rq.y * by - rq.z * bz
            )
            rig.workingTransforms[j] = Transform(pos, rot, rest.scale)
        }
        if (winterReady) {
            if (id==1 || id==3) effects.followLights(rig,data!!.surfaces[id-1].parent)
            val adjusted=hand.adjust(winter,data!!.surfaces[id-1],rig,q,sc,posWorld)
            if (adjusted !== posWorld) rootTransform.setPosition(adjusted)
        }
        hasPendingPose = postUpdateBound
    }

    /** Re-apply the latest physics pose after the SDK animation system has run. */
    fun flushSkeletonPose() {
        if (!hasPendingPose) return
        val active=styleSlots.getOrNull(activeStyleId) ?: return
        active.binding.flush()
        val eye=active.eyes ?: return
        val samples=motion?.eyes?.getOrNull(activeStyleId-SimFrame.STYLE_COUNT) ?: return
        if(samples.isNotEmpty()) {
            val step=((frameTime*30).toInt()+winter.id*23) % samples.size
            if(step!=blinkStep) runCatching {
                val shape = reaction.weights(samples[step], motion!!.indices[activeStyleId-SimFrame.STYLE_COUNT])
                if(eye.setBlendShapeWeights(shape)) blinkStep=step
            }.onFailure { active.eyes=null; Log.w("XmasSpace", "Eye weights unavailable",it) }
        }
    }

    fun close() {
        disposed=true
        effects.clear()
        hasPendingPose = false
        for (s in 0 until SimFrame.MESH_COUNT) {
            styleSlots[s]?.entity?.destroy()
            styleSlots[s] = null
        }
        headDepth?.destroy()
        headDepth = null
        haloRoot?.removeFromParent()
        haloRoot = null
        charmStarTrs.clear()
        charmThreadTrs.clear()
        root.removeFromParent()
    }

    companion object {
        private const val TAG = "XmasSpace"
        @Volatile var probeStart = -10000L
        private const val CHARM_COUNT = 6
        private val CHARM_DROPS = floatArrayOf(0.036f, 0.056f, 0.030f, 0.062f, 0.042f, 0.050f)
        // Millimeter-verified adult-head seating offsets (synced with live_mr_player.py STYLE_WEAR_FIT)
        private val STYLE_WEAR_DY = floatArrayOf(0.0f, -0.004f, -0.004f, -0.004f, -0.008f, -0.006f, -0.004f, -0.012f, -0.006f)
        private val STYLE_WEAR_SCALE = floatArrayOf(1.00f, 1.08f, 1.08f, 1.08f, 1.05f, 1.08f, 1.00f, 1.06f, 1.08f)
    }
}
