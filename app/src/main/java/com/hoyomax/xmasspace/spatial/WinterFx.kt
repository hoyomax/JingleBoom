package com.hoyomax.xmasspace.spatial

import android.util.Log
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.core.ecs.resource.TextureResource
import kotlin.math.cos
import kotlin.math.sin

internal fun rotateWinter(q: Quat, v: Vector3): Vector3 {
    val x=2f*(q.y*v.z-q.z*v.y)
    val y=2f*(q.z*v.x-q.x*v.z)
    val z=2f*(q.x*v.y-q.y*v.x)
    return Vector3(v.x+q.w*x+q.y*z-q.z*y,v.y+q.w*y+q.z*x-q.x*z,v.z+q.w*z+q.x*y-q.y*x)
}

internal class WinterFx(private val root: Entity, private val stage: Entity, private val slot: Int) {
    private class Bulb(val entity: Entity, val node: TransformComponent, val mats: List<UnlitMaterial>) {
        var lastLevel = -1f
    }
    private class Hanging(val point: Vector3, val length: Float, val node: TransformComponent) {
        val swing = OrnamentSwing()
    }
    private class Flake(val e: Entity, val tr: TransformComponent) {
        var age = 10f
        var x=0f; var y=0f; var z=0f
        var dx=0f; var dy=0f; var dz=0f
        var radius=.003f
    }
    private val bulbs = ArrayList<Bulb>()
    private val balls = ArrayList<Hanging>()
    private val snow = ArrayList<Flake>()
    private var tree: Entity? = null
    private var snowRoot: Entity? = null
    private var cursor=0
    private var lastId=0
    private var generation=0
    private var deerGlow: TextureResource? = null
    private fun towardViewer(p: Vector3, q: Quat, viewer: Vector3): Quat {
        // Map the viewer ray into hat space, then rotate +Z to that ray.
        val v=rotateWinter(Quat(-q.x,-q.y,-q.z,q.w), Vector3(viewer.x-p.x,viewer.y-p.y,viewer.z-p.z))
        val len=kotlin.math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z)
        val w=len+v.z
        val n=kotlin.math.sqrt(v.x*v.x+v.y*v.y+w*w)
        return if(n<.000001f) Quat(0f,1f,0f,0f) else Quat(-v.y/n,v.x/n,0f,w/n)
    }

    private fun makeLights(data: WinterMotion, loader: StageLoad, deer: Boolean) {
        val parent=Entity().apply { setName("xmas_tree_trim_$slot") }
        root.addChild(parent)
        tree=parent
        val stamp=generation
        val lights=if(deer) org.json.JSONArray(DEER) else data.tree.getJSONArray("lights")
        val unit=if(deer) ProceduralMeshes.createTexturedQuad("deer_glow_$slot",2f,2f)
            else ProceduralMeshes.createCuteOrb("tree_bulb_$slot",1f,stacks=6,slices=10)
        for (i in 0 until lights.length()) {
            val spec=lights.getJSONObject(i)
            val color=spec.getJSONArray("color").triple()
            val pos=spec.getJSONArray("xyz").triple()
            val radius=spec.getDouble("radius").toFloat().coerceIn(.002f,.010f)
            val node=TransformComponent().apply { setPosition(pos) }
            val part=Entity().apply {
                setName("xmas_bulb_${slot}_$i")
                components.set(node)
            }
            val layers=List(if(deer) 2 else 3) { k ->
                val tint=if (k==0) Color4(1f, .9f, .67f, 1f) else Color4(color.x,color.y,color.z,1f)
                val m=ProceduralMeshes.blessingAuraMaterial(null,tint,0f)
                val r=if(deer) radius*(if(k==0) 2.026f else 6.72f)
                    else radius*when(k){0->1.10f;1->2.12f;else->4.10f}
                part.addChild(ModelEntity(unit,m).apply {
                    setName("xmas_bulb_layer_${slot}_${i}_$k")
                    components.set(TransformComponent().apply {
                        if(deer) setPosition(Vector3(0f,0f,1.16f*radius))
                        setScaleVector(Vector3(r,r,r))
                    })
                })
                m
            }
            parent.addChild(part)
            bulbs.add(Bulb(part,node,layers))
        }
        if(deer) {
            // Stay dark until the texture binds. No untextured additive square on load.
            loader.prepare(create={
                runCatching { TextureResource.load("deer_bloom.png").apply { toGlobal() } }
                    .onFailure { Log.w("XmasSpace","Deer bloom unavailable",it) }.getOrNull()
            },attach={ tex ->
                if(tex!=null) {
                    if(stamp!=generation) tex.close() else {
                        bulbs.forEach { bulb -> bulb.mats.forEach { it.setBaseColorTexture(tex) } }
                        deerGlow=tex
                    }
                }
            })
            return
        }
        val ornaments=data.tree.getJSONArray("balls")
        for (i in 0 until ornaments.length()) {
            val row=ornaments.getJSONObject(i)
            val anchor=row.getJSONArray("xyz").triple()
            val tr=TransformComponent().apply { setPosition(anchor) }
            val pivot=Entity().apply {
                setName("xmas_ball_${slot}_$i")
                components.set(tr)
            }
            parent.addChild(pivot)
            balls.add(Hanging(anchor,row.getDouble("length").toFloat(),tr))
            val uri="asset://winter/"+row.getString("asset")
            loader.prepare(create={ runCatching { Entity.load(uri) }.onFailure {
                Log.e("XmasSpace","Cannot load ornament $uri",it)
            }.getOrNull() },attach={ item ->
                if(item!=null) {
                    if(generation==stamp) pivot.addChild(item) else item.destroy()
                }
            })
        }
    }


    private val treeBones = IntArray(12)
    private val treeFrame = FloatArray(12*12)
    private val jointFrame = FloatArray(12)

    // Parent-first current joint transforms. No intermediate object per lamp influence.
    fun followLights(rig: HatSkeletonBinding.Ready, parent: IntArray) {
        if (bulbs.size != 15 && bulbs.size != 14) return
        treeBones.fill(-1)
        rig.jointToCanonical.forEachIndexed { j,b -> if (b in 0..11) treeBones[b]=j }
        if (treeBones.any { it < 0 }) return
        val f=treeFrame
        val m=jointFrame
        for (b in 0..11) {
            val tr=rig.workingTransforms[treeBones[b]]
            val q=tr.quaternion
            val s=tr.scale
            val p=tr.position
            val x=q.x
            val y=q.y
            val z=q.z
            val w=q.w
            m[0]=(1f-2f*(y*y+z*z))*s.x
            m[1]=2f*(x*y-z*w)*s.y
            m[2]=2f*(x*z+y*w)*s.z
            m[3]=p.x
            m[4]=2f*(x*y+z*w)*s.x
            m[5]=(1f-2f*(x*x+z*z))*s.y
            m[6]=2f*(y*z-x*w)*s.z
            m[7]=p.y
            m[8]=2f*(x*z-y*w)*s.x
            m[9]=2f*(y*z+x*w)*s.y
            m[10]=(1f-2f*(x*x+y*y))*s.z
            m[11]=p.z
            if (parent[b]<0) {
                m.copyInto(f,b*12)
            } else {
                for (r in 0..2) {
                    val t=parent[b]*12+r*4
                    val dest=b*12+r*4
                    for (c in 0..3) f[dest+c]=f[t]*m[c]+f[t+1]*m[c+4]+f[t+2]*m[c+8]
                    f[dest+3]+=f[t+3]
                }
            }
        }
        val a=if (bulbs.size==14) deerSkin else bulbSkin
        bulbs.forEachIndexed { i, bulb ->
            var x=0f
            var y=0f
            var z=0f
            for (j in 0..3) {
                val k=(4*i+j)*5
                val b=a[k].toInt()*12
                x+=f[b]*a[k+1]+f[b+1]*a[k+2]+f[b+2]*a[k+3]+f[b+3]*a[k+4]
                y+=f[b+4]*a[k+1]+f[b+5]*a[k+2]+f[b+6]*a[k+3]+f[b+7]*a[k+4]
                z+=f[b+8]*a[k+1]+f[b+9]*a[k+2]+f[b+10]*a[k+3]+f[b+11]*a[k+4]
            }
            bulb.node.setPosition(Vector3(x,y,z))
        }
    }

    // Canonical index, then weight * inverseBind * [authored bulb centre, 1].
    private companion object {
        const val DEER = """[{"radius":0.00465,"xyz":[-0.09651512,0.16633835,0.00332036],"color":[1.0,0.858824,0.219608]},{"radius":0.00465,"xyz":[-0.04801224,0.17721134,0.00357327],"color":[1.0,0.160784,0.121569]},{"radius":0.00465,"xyz":[-0.08889602,0.21586884,-0.00946418],"color":[0.180392,0.741176,1.0]},{"radius":0.00465,"xyz":[-0.11070646,0.21876944,0.01225645],"color":[0.2,0.960784,0.341176]},{"radius":0.00465,"xyz":[-0.12416619,0.24806487,-0.02381001],"color":[0.941176,0.219608,0.980392]},{"radius":0.00465,"xyz":[-0.12653259,0.25645961,0.01174081],"color":[1.0,0.160784,0.121569]},{"radius":0.00465,"xyz":[-0.15672572,0.27412333,-0.01715352],"color":[1.0,0.858824,0.219608]},{"radius":0.00465,"xyz":[0.09562838,0.16796246,0.00427991],"color":[0.2,0.960784,0.341176]},{"radius":0.00465,"xyz":[0.04652785,0.17975058,0.00292431],"color":[0.180392,0.741176,1.0]},{"radius":0.00465,"xyz":[0.08488921,0.21747861,-0.01101482],"color":[0.941176,0.219608,0.980392]},{"radius":0.00465,"xyz":[0.10795592,0.21992047,0.01097143],"color":[1.0,0.160784,0.121569]},{"radius":0.00465,"xyz":[0.11937159,0.24896735,-0.024476],"color":[1.0,0.858824,0.219608]},{"radius":0.00465,"xyz":[0.12739033,0.25946978,0.01190467],"color":[0.180392,0.741176,1.0]},{"radius":0.00465,"xyz":[0.1569387,0.27668807,-0.01200545],"color":[0.2,0.960784,0.341176]}]"""
        val bulbSkin = floatArrayOf(
            0f, -0.013938929f, 0.022815207f, 0.0321707055f, 0.343114316f,
            1f, 0.00762972096f, 0.00108195143f, 0.00835649669f, 0.187809706f,
            5f, -0.0126262121f, 0.00450489856f, 0.0291409846f, 0.310801059f,
            6f, -0.0048192828f, -0.00656107441f, 0.0152459191f, 0.158274904f,
            0f, 0.0170666333f, 0.0174694285f, 0.0140690207f, 0.220844269f,
            3f, 0.00605790084f, -0.00101947796f, 0.00543003809f, 0.0950921029f,
            5f, 0.0323789753f, 0.0113557959f, 0.0266918764f, 0.418987811f,
            6f, 0.0221548025f, -0.00530358497f, 0.0152627816f, 0.265075803f,
            0f, 0.00671846559f, 0.00786131527f, -0.00670388015f, 0.0920510143f,
            5f, 0.0337441452f, 0.0154427886f, -0.0336708911f, 0.462335169f,
            6f, 0.022522619f, -0.00461534783f, -0.0256915223f, 0.328495979f,
            7f, 0.00791786425f, -0.00733293593f, -0.00968808681f, 0.117117807f,
            5f, -0.0191164613f, 0.0173277743f, -0.0406984501f, 0.466991484f,
            6f, -0.0171334986f, -0.00704037538f, -0.0312108137f, 0.371906132f,
            7f, -0.0061019524f, -0.00971963443f, -0.0106687453f, 0.130755365f,
            8f, -0.000141901808f, -0.00407902943f, -0.00211258931f, 0.0303470194f,
            5f, -0.035564661f, 0.0244065281f, 0.0120003484f, 0.389196664f,
            6f, -0.0355392992f, 0.00111687067f, 0.0149922594f, 0.398108721f,
            7f, -0.0140931727f, -0.00939467642f, 0.00716296444f, 0.168423474f,
            8f, 0.00201935368f, -0.00528363092f, 0.00222406769f, 0.0442711413f,
            5f, -0.000989950611f, 0.0209559854f, 0.0251398906f, 0.277605712f,
            6f, 0.000600116095f, 0.00840546098f, 0.0344083942f, 0.379373819f,
            7f, 0.00203648792f, -0.00715747243f, 0.0206531622f, 0.229008406f,
            8f, 0.0121856192f, -0.00370521727f, 0.00435279123f, 0.11401204f,
            5f, 0.0181003697f, 0.0165180583f, 0.0023221809f, 0.212762818f,
            6f, 0.0287940614f, 0.0106710093f, 0.00159840193f, 0.344575882f,
            7f, 0.0222702138f, -0.0045004636f, -0.000146182938f, 0.26241976f,
            8f, 0.0139983362f, 0.00149003905f, -0.0126060145f, 0.180241555f,
            5f, 0.00554128597f, 0.016138941f, -0.0111773079f, 0.158459842f,
            6f, 0.00874512177f, 0.0174045917f, -0.0246396493f, 0.33899346f,
            7f, 0.00678852061f, 2.25698695e-05f, -0.0234775096f, 0.316783458f,
            8f, -0.00197780039f, -0.00634348346f, -0.0151349287f, 0.18576324f,
            5f, -0.00828169286f, 0.0164385568f, -0.00561757432f, 0.143613771f,
            6f, -0.0227747299f, 0.0199859403f, -0.0120475665f, 0.350941509f,
            7f, -0.0229023919f, 1.85001445e-05f, -0.010379835f, 0.342037052f,
            8f, -0.00423359498f, -0.0133634228f, 0.000577295024f, 0.163407654f,
            5f, -0.00705650356f, 0.0137783652f, 0.00483979331f, 0.122092225f,
            6f, -0.0193306673f, 0.0181360543f, 0.0144885713f, 0.327763587f,
            7f, -0.0196259916f, -0.000544577197f, 0.0166401193f, 0.349032223f,
            8f, 0.00607588328f, -0.0121658463f, 0.0109704267f, 0.201111957f,
            6f, 0.00701338705f, 0.0160483848f, 0.0110439453f, 0.197286785f,
            7f, 0.0108864345f, 0.00880599394f, 0.0158316232f, 0.293309391f,
            8f, 0.0174071454f, 0.00676904386f, 0.0038470712f, 0.284331232f,
            9f, 0.0104695857f, -0.0056160274f, 0.00785073824f, 0.225072592f,
            7f, 0.0137676457f, 0.0114969723f, -0.0045646322f, 0.259715885f,
            8f, 0.00435512653f, 0.00889127608f, -0.0131317731f, 0.294473857f,
            9f, 0.00713789649f, -0.00310311653f, -0.00936462265f, 0.258920521f,
            10f, 0.0042576855f, -0.00486372551f, -0.00939972606f, 0.186889723f,
            6f, -0.00459218351f, 0.0162232667f, -0.00799630024f, 0.184020802f,
            7f, -0.0101657426f, 0.0115661025f, -0.0142984772f, 0.343763798f,
            8f, -0.010269884f, -0.0104179187f, -0.00491854455f, 0.295905769f,
            9f, -0.00829305686f, -0.00974312611f, -0.00489320187f, 0.176309645f,
            6f, -0.00626379577f, 0.0154168773f, -0.000533424318f, 0.144344613f,
            7f, -0.0154373273f, 0.01686389f, -0.000215858032f, 0.330849081f,
            8f, -0.00870155729f, -0.00801935419f, 0.00938655436f, 0.32052061f,
            9f, -0.0107690338f, -0.00863401033f, 0.00361855794f, 0.204285681f,
            7f, -0.00301058707f, 0.0169686545f, 0.0104224328f, 0.229383528f,
            8f, 0.00154955324f, 0.00687577529f, 0.0153391594f, 0.302654386f,
            9f, -0.00422106544f, -0.00114813563f, 0.0130098686f, 0.264812768f,
            10f, 0.00788888894f, -0.00359553099f, 0.00894752424f, 0.203149304f
        )
        val deerSkin = floatArrayOf(
            5f, -0.0326467191f, 0.0275531395f, -0.0147505162f, 0.997928024f,
            6f, -5.97881609e-05f, -0.000144992939f, -1.79406853e-05f, 0.0020719762f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            5f, 0.00272958705f, 0.00650585004f, 0.0128921771f, 0.994787937f,
            6f, 5.35444284e-05f, -0.000453763556f, 8.75426469e-05f, 0.00521206254f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            5f, 0.00302980306f, 0.0489807813f, -0.00210589867f, 0.788351738f,
            6f, 0.00126543787f, -0.00686464209f, -0.000309733193f, 0.211648262f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            5f, -0.015660593f, 0.0561526293f, 0.00364046337f, 0.722056568f,
            6f, -0.00552548374f, -0.00505860279f, 0.0021498057f, 0.277943432f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            5f, 0.00277397808f, 0.049413908f, -0.00861712361f, 0.452608526f,
            6f, 0.00187492907f, 0.00751076621f, -0.0110351828f, 0.547391474f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            5f, -0.00389425237f, 0.035025931f, 0.00330958287f, 0.298692584f,
            6f, -0.00957639286f, 0.0154723417f, 0.00780090126f, 0.701307416f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            5f, -0.00109042023f, 0.0286016738f, -0.00377850166f, 0.191050172f,
            6f, -0.00918930816f, 0.0430746697f, -0.0175952851f, 0.808949828f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            8f, 0.0318526451f, 0.0282568143f, -0.0129412825f, 0.996620227f,
            9f, 9.46616888e-05f, -0.000233513386f, -2.35681723e-05f, 0.00337977308f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            8f, -0.00525042766f, 0.00757111301f, 0.0139867249f, 0.990914589f,
            9f, -0.000116560952f, -0.000778865197f, 0.000160521044f, 0.00908541126f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            8f, -0.00622000767f, 0.0469325248f, -0.00104445863f, 0.769980586f,
            9f, -0.00238872116f, -0.00764741344f, -0.000109138013f, 0.230019414f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            8f, 0.0131468325f, 0.054350135f, 0.00408503366f, 0.705886981f,
            9f, 0.00491615603f, -0.00550558132f, 0.00242392988f, 0.294113019f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            8f, -0.00439999703f, 0.0471868618f, -0.00745928028f, 0.441177444f,
            9f, -0.00424058179f, 0.00664297428f, -0.0102124562f, 0.558822556f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            8f, 0.00342802353f, 0.0337164647f, 0.00334478782f, 0.280572891f,
            9f, 0.00933912361f, 0.0180274478f, 0.00845418041f, 0.719427109f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f,
            8f, 0.00132864592f, 0.0260392823f, -0.00254592464f, 0.171461331f,
            9f, 0.0108766179f, 0.0460006444f, -0.0138922983f, 0.828538669f,
            0f, 0f, 0f, 0f, 0f,
            0f, 0f, 0f, 0f, 0f
        )
    }

    private fun makeSnow() {
        val parent=Entity().apply { setName("xmas_kick_snow_$slot") }
        stage.addChild(parent)
        snowRoot=parent
        val mesh=ProceduralMeshes.createCuteOrb("kick_flake_$slot",1f,stacks=4,slices=6)
        val material=ProceduralMeshes.unlitMaterial(Color4(.86f,.96f,1f,1f))
        repeat(36) { i ->
            val tr=TransformComponent()
            val entity=ModelEntity(mesh,material).apply {
                setName("xmas_kick_flake_${slot}_$i")
                components.set(tr)
                enabled=false
            }
            parent.addChild(entity)
            snow.add(Flake(entity,tr))
        }
    }

    private fun burst(p: Vector3, q: Quat, sc: Float, seed: Int) {
        repeat(9) { k ->
            val f=snow[cursor++ % snow.size]
            val a=seed * 1.72f + k * 2.4f
            val c=cos(a); val s=sin(a)
            val lip=rotateWinter(q,Vector3(-.0102f+.062f*c,.19055f,.016f+.055f*s))
            f.x=p.x+lip.x*sc; f.y=p.y+lip.y*sc; f.z=p.z+lip.z*sc
            val vel=rotateWinter(q,Vector3(.21f*c,.19f+.17f*absSin(a*3f),.20f*s))
            f.dx=vel.x*sc; f.dy=vel.y*sc; f.dz=vel.z*sc
            f.radius=(.0017f+.0032f*absSin(a*13f))*sc
            f.age=0f
            f.e.enabled=true
        }
    }
    private fun absSin(a: Float) = kotlin.math.abs(sin(a))

    fun step(t: WinterClock, now: Float, p: Vector3, q: Quat, sc: Float, data: WinterMotion, loader: StageLoad, viewer: Vector3) {
        if (t.id!=lastId) {
            clear()
            lastId=t.id
        }
        if (t.id==1 || t.id==3) {
            if(tree==null) makeLights(data,loader,t.id==3)
            val facing=if(t.id==3) towardViewer(p,q,viewer) else null
            bulbs.forEachIndexed { i, bulb ->
                val level=if(t.id==3) {
                    val phase=(i%7)+(if(i>=7) 1.54f else 0f)
                    val u=.5f+.5f*cos(6.2831853f*((now%1.5f)/1.5f-phase/7f))
                    .045f+.955f*u*u*u
                } else t.lightLevel(now,i,bulbs.size)
                val on=level>.012f && (t.id!=3 || deerGlow!=null)
                if (bulb.entity.selfEnabled!=on) bulb.entity.enabled=on
                if (!on) return@forEachIndexed
                if (facing!=null) bulb.node.setQuaternion(facing)
                // Skip redundant material writes below one 8-bit level. Still update orientation.
                if (kotlin.math.abs(level-bulb.lastLevel)<.0038f) return@forEachIndexed
                bulb.lastLevel=level
                if (facing!=null) {
                    bulb.mats[0].setOpacity(.91f*level)
                    bulb.mats[1].setOpacity(.98f*level)
                } else {
                    bulb.mats[0].setOpacity(.88f*level)
                    bulb.mats[1].setOpacity(.33f*level)
                    bulb.mats[2].setOpacity(.105f*level)
                }
            }
            balls.forEachIndexed { i,ball ->
                val d=rotateWinter(q,ball.point)
                ball.node.setQuaternion(ball.swing.step(t.dt,p.x+d.x*sc,p.y+d.y*sc,p.z+d.z*sc,
                    q.x,q.y,q.z,q.w,ball.length*sc,i,t.state==SimFrame.HAT_HELD,t.state==SimFrame.HAT_WORN))
            }
        }
        if (t.id==12) {
            if (snowRoot==null) makeSnow()
            for (event in data.kicks) if(t.crosses(event)) burst(p,q,sc,event)
            for(f in snow) {
                if (f.age>=.84f) continue
                f.age+=t.dt
                if (f.age>=.84f) { f.e.enabled=false; continue }
                f.dy-=1.22f*t.dt
                f.x+=(f.dx+.026f*sin(15f*f.age))*t.dt
                f.y+=f.dy*t.dt; f.z+=f.dz*t.dt
                val r=f.radius*((.84f-f.age)*3f).coerceIn(0f,1f)
                f.tr.setPosition(Vector3(f.x,f.y,f.z))
                f.tr.setScaleVector(Vector3(r,r*.84f,r))
            }
        }
    }
    fun clear() {
        lastId=0
        generation++
        tree?.destroy(); tree=null
        deerGlow?.close(); deerGlow=null
        snowRoot?.destroy(); snowRoot=null
        snow.clear(); balls.clear(); bulbs.clear()
    }
}
