package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

/**
 * Multi-style pooled 3D Magical Star & Pixie-Dust VFX system for PICO Space Pro:
 * - Style 0 (`fusion`, DEFAULT): Style 1 (8-Color Disney Filigree Stars + Frost Crystals) + Style 2 (MJ V9 A2 Aurora Cyan/Orchid/Gold Silk Helix Stardust) layered together!
 * - Style 1 (`classic`): Refined Disney 8-Color Filigree Stars + Frost Glints
 * - Style 2 (`helix` = MJ V9 A2): Electric Turquoise / Orchid Magenta / Warm Gold Braided Stardust
 * - Style 3 (`nebula` = MJ V9 C4): Incandescent Copper-Gold / Cosmic Sapphire Nebula Comet Sparks
 *
 * Drives continuous magic trails behind BOTH flying Santa hats AND flying snowballs,
 * plus celebratory starbursts on landing, auto-replenish, Doubao color swap, recall,
 * right-hand wand-swipe dress-all, and snowball impact!
 */
internal class MagicTrailVfx(private val stageRoot: Entity) {

    private class Particle(
        val entity: Entity,
        val model: ModelEntity,
        val transform: TransformComponent
    ) {
        var active = false
        var age = 0f
        var life = 0.6f
        var px = 0f; var py = 0f; var pz = 0f
        var vx = 0f; var vy = 0f; var vz = 0f
        var spinAngle = 0f
        var spinSpeed = 5f
        var baseScale = 1f
        var twinklePhase = 0f
    }

    var styleIndex: Int = STYLE_FUSION
        private set
    /** Toggle false when an external custom VFX plugin owns flight/landing particles (zero idle GPU/CPU cost). */
    var builtInEnabled: Boolean = true
        set(value) {
            if (field == value) return
            field = value
            if (!value) clearActiveParticles()
        }

    fun clearActiveParticles() {
        for (p in pool) {
            if (p.active) {
                p.active = false
                if (p.entity.selfEnabled) p.entity.enabled = false
            }
        }
        activeCount = 0
        tipSnowTimer.fill(0f)
    }

    private val pool = ArrayList<Particle>(POOL_SIZE)
    private var palettes: Array<Array<UnlitMaterial>> = emptyArray()
    private var activeCount = 0
    private var cursor = 0
    private var lastClock = -1f
    private var emitAccum = 0f
    private var tipSnowAccum = 0f
    private var haloGlintAccum = 0f
    private val tipSnowTimer = FloatArray(SimFrame.HAT_COUNT)
    private var rng = 0x51A7F00D

    private fun nextFloat(): Float {
        var x = rng
        x = x xor (x shl 13)
        x = x xor (x ushr 17)
        x = x xor (x shl 5)
        rng = if (x != 0) x else 0x1234567
        return (rng ushr 8).toFloat() / 16777216f
    }

    fun setStyle(index: Int) {
        val next = ((index % 4) + 4) % 4
        if (next == styleIndex) return
        styleIndex = next
        applyPaletteToPool()
    }

    fun cycleStyle(): Int {
        setStyle((styleIndex + 1) % 4)
        return styleIndex
    }

    fun styleLabelZh(): String = when (styleIndex) {
        STYLE_FUSION -> "1+2·极光星光融合"
        STYLE_CLASSIC -> "1·经典迪士尼"
        STYLE_HELIX -> "2·极光丝带A2"
        else -> "3·星云彗尾C4"
    }

    private fun applyPaletteToPool() {
        val pal = palettes.getOrNull(styleIndex) ?: return
        if (pal.isEmpty()) return
        for (i in pool.indices) {
            val comp = pool[i].model.components[ModelComponent::class.java] ?: continue
            comp.materials[0] = pal[i % pal.size]
        }
    }

    fun attachMeshes(load: StageLoad) {
        palettes = arrayOf(
            // Style 0 (DEFAULT): Style 1 + Style 2 Fusion (Electric Turquoise + Orchid Magenta + Champagne Gold + Disney Prismatic Jewel Stars!)
            arrayOf(
                ProceduralMeshes.unlitMaterial(Color4(0.06f, 0.92f, 1.00f, 1f)), // A2 electric turquoise
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.86f, 0.28f, 1f)), // Disney fairy gold
                ProceduralMeshes.unlitMaterial(Color4(0.96f, 0.34f, 0.95f, 1f)), // A2 orchid magenta
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.99f, 0.94f, 1f)), // starlight white
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.45f, 0.78f, 1f)), // Disney pixie rose
                ProceduralMeshes.unlitMaterial(Color4(0.42f, 1.00f, 0.80f, 1f)), // aurora mint
                ProceduralMeshes.unlitMaterial(Color4(0.70f, 0.46f, 1.00f, 1f)), // enchanted lavender
                ProceduralMeshes.unlitMaterial(Color4(0.35f, 0.96f, 1.00f, 1f))  // ice frost cyan
            ),
            // Style 1: Refined 8-Color Disney Classic Filigree
            arrayOf(
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.87f, 0.30f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.99f, 0.92f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(0.32f, 0.92f, 1.00f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.45f, 0.78f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(0.76f, 0.56f, 1.00f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(0.45f, 1.00f, 0.78f, 1f))
            ),
            // Style 2: MJ V9 A2 Aurora Silk Helix
            arrayOf(
                ProceduralMeshes.unlitMaterial(Color4(0.06f, 0.90f, 1.00f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(0.95f, 0.34f, 0.96f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.80f, 0.28f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(0.38f, 0.97f, 1.00f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(0.68f, 0.46f, 1.00f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.98f, 0.92f, 1f))
            ),
            // Style 3: MJ V9 C4 Celestial Nebula Comet
            arrayOf(
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.60f, 0.22f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.86f, 0.56f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(0.22f, 0.55f, 1.00f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(0.96f, 0.42f, 0.26f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(0.55f, 0.80f, 1.00f, 1f)),
                ProceduralMeshes.unlitMaterial(Color4(1.00f, 0.96f, 0.88f, 1f))
            )
        )

        var fourStarMesh: MeshResource? = null
        var sixCrystalMesh: MeshResource? = null
        fun maybeBuildPool() {
            val m4 = fourStarMesh ?: return
            val m6 = sixCrystalMesh ?: return
            if (pool.isNotEmpty()) return
            val pal = palettes[styleIndex]
            for (i in 0 until POOL_SIZE) {
                val ent = Entity().apply { setName("xmas_magic_star_$i") }
                val tr = TransformComponent()
                ent.components.set(tr)
                val mesh = if (i % 3 == 0) m6 else m4
                val mat = pal[i % pal.size]
                val model = ModelEntity(mesh, mat).apply { setName("xmas_magic_star_m_$i") }
                ent.addChild(model)
                ent.enabled = false
                stageRoot.addChild(ent)
                pool.add(Particle(ent, model, tr))
            }
        }

        load.mesh(
            key = "xmas_disney_four_star",
            create = { ProceduralMeshes.createFourPointStar("xmas_disney_four_star", outerRadius = 0.026f, innerRadius = 0.0055f) }
        ) { mesh ->
            fourStarMesh = mesh
            maybeBuildPool()
        }
        load.mesh(
            key = "xmas_frost_six_crystal",
            create = { ProceduralMeshes.createSixPointCrystal("xmas_frost_six_crystal", outerRadius = 0.022f, innerRadius = 0.0055f) }
        ) { mesh ->
            sixCrystalMesh = mesh
            maybeBuildPool()
        }
    }

    private fun spawn(
        px: Float, py: Float, pz: Float,
        vx: Float, vy: Float, vz: Float,
        life: Float, baseScale: Float,
        preferCrystal: Boolean = false
    ) {
        if (pool.isEmpty()) return
        if (preferCrystal) {
            while (cursor % 3 != 0) cursor++
        }
        val p = pool[cursor % pool.size]
        cursor++
        if (!p.active) activeCount++
        p.active = true
        p.age = 0f
        p.life = life
        p.px = px; p.py = py; p.pz = pz
        p.vx = vx; p.vy = vy; p.vz = vz
        p.spinAngle = nextFloat() * (2f * PI.toFloat())
        p.spinSpeed = if (preferCrystal) {
            (1.6f + nextFloat() * 2.4f) * (if (nextFloat() > 0.5f) 1f else -1f)
        } else {
            (4.5f + nextFloat() * 8.5f) * (if (nextFloat() > 0.5f) 1f else -1f)
        }
        p.baseScale = baseScale
        p.twinklePhase = nextFloat() * 6.28f
        if (!p.entity.selfEnabled) p.entity.enabled = true
    }

    private fun burstAt(hx: Float, hy: Float, hz: Float, count: Int, speedMin: Float, speedMax: Float, scaleMul: Float = 1f) {
        for (k in 0 until count) {
            val a = (2.0 * PI * k / count.coerceAtLeast(1)).toFloat() + (nextFloat() - 0.5f) * 0.25f
            val spd = speedMin + nextFloat() * (speedMax - speedMin)
            spawn(
                px = hx + cos(a) * 0.08f,
                py = hy + (nextFloat() - 0.35f) * 0.08f,
                pz = hz + sin(a) * 0.08f,
                vx = cos(a) * spd,
                vy = 0.22f + nextFloat() * 0.48f,
                vz = sin(a) * spd,
                life = 0.48f + nextFloat() * 0.36f,
                baseScale = (0.70f + nextFloat() * 0.80f) * scaleMul
            )
        }
    }

    fun stepFromSim(output: FloatArray) {
        if (!builtInEnabled || pool.isEmpty()) return
        val clock = output[SimFrame.OUT_CLOCK]
        val dt = if (lastClock < 0f) 1f / 60f else (clock - lastClock).coerceIn(0f, 0.05f)
        lastClock = clock

        emitAccum += dt
        val shouldEmit = emitAccum >= 0.015f
        if (shouldEmit) emitAccum = 0f

        // 1. Continuous style-matched magic trail behind every flying Santa hat
        if (shouldEmit) {
            for (i in 0 until SimFrame.HAT_COUNT) {
                val base = SimFrame.hatBase(i)
                val state = output[base + 0].toInt()
                val vis = output[base + 1] > 0.5f
                if (!vis || state != SimFrame.HAT_FLYING) continue
                val hx = output[base + 3]
                val hy = output[base + 4] + 0.08f
                val hz = output[base + 5]
                val perTick = if (styleIndex == STYLE_FUSION || styleIndex == STYLE_HELIX) 2 else 1
                repeat(perTick) { k ->
                    val ang = clock * 12f + k * 3.14f + nextFloat() * 0.9f
                    val r = 0.030f + nextFloat() * 0.055f
                    spawn(
                        px = hx + cos(ang) * r,
                        py = hy + sin(ang) * r * 0.7f,
                        pz = hz + (nextFloat() - 0.5f) * 0.05f,
                        vx = cos(ang) * 0.14f,
                        vy = 0.06f + nextFloat() * 0.14f,
                        vz = sin(ang) * 0.14f,
                        life = 0.42f + nextFloat() * 0.28f,
                        baseScale = 0.50f + nextFloat() * 0.55f
                    )
                }
            }
        }

        // 2. Refined Event bursts: Landing, Doubao Recolor, Recall, Right-Hand Swipe-All (snowballs stay realistic non-glowing!)
        val evt = output[SimFrame.OUT_EVENT].toInt()
        val evtHat = output[SimFrame.OUT_EVENT_HAT].toInt()
        when (evt) {
            SimFrame.EVT_LANDED -> if (evtHat in 0 until SimFrame.HAT_COUNT) {
                val base = SimFrame.hatBase(evtHat)
                burstAt(output[base + 3], output[base + 4] + 0.06f, output[base + 5], 10, 0.26f, 0.62f, 0.85f)
                tipSnowTimer[evtHat] = 2.65f // Tail-end airy snowflakes drifting down from the hat tip!
            }
            SimFrame.EVT_RECOLORED -> if (evtHat in 0 until SimFrame.HAT_COUNT) {
                val base = SimFrame.hatBase(evtHat)
                burstAt(output[base + 3], output[base + 4] + 0.09f, output[base + 5], 10, 0.24f, 0.58f, 0.88f)
                tipSnowTimer[evtHat] = 1.80f
            }
            SimFrame.EVT_RECALLED -> {
                for (i in 0 until SimFrame.TRAY_SLOTS) {
                    val base = SimFrame.hatBase(i)
                    if (output[base + 1] > 0.5f) {
                        burstAt(output[base + 3], output[base + 4] + 0.08f, output[base + 5], 6, 0.18f, 0.42f, 0.72f)
                    }
                }
            }
            SimFrame.EVT_SWIPE_ALL -> {
                for (i in 0 until SimFrame.HAT_COUNT) {
                    val base = SimFrame.hatBase(i)
                    if (output[base + 0].toInt() == SimFrame.HAT_FLYING) {
                        burstAt(output[base + 3], output[base + 4] + 0.06f, output[base + 5], 8, 0.24f, 0.56f, 0.80f)
                    }
                }
            }
            SimFrame.EVT_STYLE_CHANGED -> {
                for (i in 0 until SimFrame.TRAY_SLOTS) {
                    val base = SimFrame.hatBase(i)
                    if (output[base + 1] > 0.5f) {
                        burstAt(output[base + 3], output[base + 4] + 0.08f, output[base + 5], 6, 0.18f, 0.42f, 0.72f)
                    }
                }
            }
        }

        // 3. Ethereal floating golden stardust aura drifting softly from active Star Beanie (style 6) 3D Star Halo!
        haloGlintAccum += dt
        if (haloGlintAccum >= 0.095f) {
            haloGlintAccum = 0f
            for (i in 0 until SimFrame.HAT_COUNT) {
                val base = SimFrame.hatBase(i)
                if (output[base + 1] <= 0.5f || SimFrame.meshId(output, i) != SimFrame.STYLE_STAR_BEANIE) continue
                val sc = output[base + 10]
                val ang = nextFloat() * (2f * PI.toFloat())
                val r = (0.04f + nextFloat() * 0.08f) * sc
                spawn(
                    px = output[base + 3] + cos(ang) * r,
                    py = output[base + 4] + (0.21f + nextFloat() * 0.06f) * sc,
                    pz = output[base + 5] + sin(ang) * r,
                    vx = cos(ang) * 0.04f,
                    vy = 0.08f + nextFloat() * 0.09f,
                    vz = sin(ang) * 0.04f,
                    life = 0.55f + nextFloat() * 0.40f,
                    baseScale = 0.34f + nextFloat() * 0.30f
                )
            }
        }

        // 4. Auto-replenish sparkle pop + tail-end snowflakes gently fluttering down from hat tip (pom-pom)!
        val repHat = output[SimFrame.OUT_REPLENISH_HAT].toInt()
        if (repHat in 0 until SimFrame.HAT_COUNT) {
            val base = SimFrame.hatBase(repHat)
            burstAt(output[base + 3], output[base + 4] + 0.07f, output[base + 5], 10, 0.22f, 0.52f, 0.85f)
            tipSnowTimer[repHat] = 1.25f
        }

        tipSnowAccum += dt
        val emitTipSnow = tipSnowAccum >= 0.060f
        if (emitTipSnow) tipSnowAccum = 0f
        for (i in 0 until SimFrame.HAT_COUNT) {
            if (tipSnowTimer[i] <= 0f) continue
            tipSnowTimer[i] = (tipSnowTimer[i] - dt).coerceAtLeast(0f)
            if (!emitTipSnow) continue
            val base = SimFrame.hatBase(i)
            if (output[base + 1] <= 0.5f) continue
            val hx = output[base + 3]; val hy = output[base + 4]; val hz = output[base + 5]
            val qx = output[base + 6]; val qy = output[base + 7]; val qz = output[base + 8]; val qw = output[base + 9]
            val sc = output[base + 10]
            val stId = SimFrame.hatStyle(output, i)
            val lx = STYLE_TIP_X[stId] * sc; val ly = STYLE_TIP_Y[stId] * sc; val lz = STYLE_TIP_Z[stId] * sc
            val tx = 2f * (qy * lz - qz * ly); val ty = 2f * (qz * lx - qx * lz); val tz = 2f * (qx * ly - qy * lx)
            val tipX = hx + lx + qw * tx + (qy * tz - qz * ty)
            val tipY = hy + ly + qw * ty + (qz * tx - qx * tz)
            val tipZ = hz + lz + qw * tz + (qx * ty - qy * tx)
            spawn(
                px = tipX + (nextFloat() - 0.5f) * 0.032f,
                py = tipY + (nextFloat() - 0.5f) * 0.022f,
                pz = tipZ + (nextFloat() - 0.5f) * 0.032f,
                vx = (nextFloat() - 0.5f) * 0.12f,
                vy = -0.15f - nextFloat() * 0.18f,
                vz = (nextFloat() - 0.5f) * 0.08f,
                life = 1.15f + nextFloat() * 0.65f,
                baseScale = 0.58f + nextFloat() * 0.55f,
                preferCrystal = true
            )
        }

        // 5. Integrate twinkling stars & gently swaying snowflakes (O(1) skip when idle!)
        if (activeCount <= 0) return
        for (p in pool) {
            if (!p.active) continue
            p.age += dt
            if (p.age >= p.life) {
                p.active = false
                activeCount--
                if (p.entity.selfEnabled) p.entity.enabled = false
                continue
            }
            p.vy -= 0.72f * dt
            p.vx *= (1f - 2.3f * dt).coerceAtLeast(0.5f)
            p.vz *= (1f - 2.3f * dt).coerceAtLeast(0.5f)
            p.px += p.vx * dt
            p.py += p.vy * dt
            p.pz += p.vz * dt
            p.spinAngle += p.spinSpeed * dt

            val u = p.age / p.life
            val env = if (u < 0.16f) (u / 0.16f) else (1f - (u - 0.16f) / 0.84f)
            val twinkle = 0.62f + 0.38f * sin(p.age * 24f + p.twinklePhase)
            val s = (p.baseScale * env * twinkle).coerceAtLeast(0.001f)

            p.transform.setPosition(Vector3(p.px, p.py, p.pz))
            val half = p.spinAngle * 0.5f
            p.transform.setQuaternion(Quat(0f, sin(half * 0.6f), sin(half), cos(half)))
            p.transform.setScaleVector(Vector3(s, s, s))
        }
    }

    fun close() {
        for (p in pool) {
            p.entity.removeFromParent()
        }
        pool.clear()
        activeCount = 0
    }

    companion object {
        const val STYLE_FUSION = 0
        const val STYLE_CLASSIC = 1
        const val STYLE_HELIX = 2
        const val STYLE_NEBULA = 3
        private const val POOL_SIZE = 72
        // Per-style local hat peak / pom-pom tip coordinates (matches all 9 rigged GLB assets!)
        private val STYLE_TIP_X = floatArrayOf(-0.148f, 0.0f,  0.105f, 0.0f,  0.105f, 0.025f, 0.0f,  0.0f,  0.0f)
        private val STYLE_TIP_Y = floatArrayOf( 0.186f, 0.205f, 0.265f, 0.155f, 0.165f, 0.255f, 0.210f, 0.215f, 0.165f)
        private val STYLE_TIP_Z = floatArrayOf(-0.044f, 0.0f, -0.010f, 0.0f, -0.010f, -0.030f, 0.0f,  0.0f,  0.0f)
    }
}
