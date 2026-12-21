"""Create the handoff diff against the exact app source, leaving 01's files untouched."""
from alive import *
import difflib
java=Path('app/src/main/java/com/hoyomax/xmasspace')
patch=[]
def edit(rel,edits):
    f=java/rel
    before=(ROOT/f).read_text(encoding='utf-8')
    after=before
    for a,b in edits:
        assert a in after,a
        after=after.replace(a,b,1)
    patch.extend(difflib.unified_diff(before.splitlines(True),after.splitlines(True),'a/'+f.as_posix(),'b/'+f.as_posix()))
edit('spatial/GiftOpening.kt',[
('import com.pico.spatial.core.ecs.Entity','''import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.BlendShapeControllerComponent'''),
('private class Visual(model: Entity, name: String) {','''private class Visual(private val model: Entity, name: String) {
        private var skin: BlendShapeControllerComponent?=null
        private var lastFrame=-1f
        private var retryAt=0f
        private var sample=mutableListOf<Float>()
        fun deform(id:Int, frame:Float, table:Array<FloatArray>) {
            val bow=id==19
            val count=if (bow) 8 else 6
            val offset=if (bow) 0 else id*6
            val t=frame.coerceIn(0f,table.lastIndex.toFloat())
            if (lastFrame==t || frame<retryAt) return
            runCatching {
                if (skin==null) {
                    val target=model.findEntity(if (bow) "BakedBow" else "BakedGift_$id")
                    if (target==null || target.components[ModelComponent::class.java]==null) {
                        retryAt=frame+1f
                        return
                    }
                    if (target.components[BlendShapeControllerComponent::class.java]==null)
                        target.components.set(BlendShapeControllerComponent())
                    skin=target.components[BlendShapeControllerComponent::class.java]
                    sample=MutableList(count) { 0f }
                }
                val a=t.toInt()
                val b=minOf(a+1,table.lastIndex)
                for (k in 0 until count) {
                    val w=table[a][offset+k]
                    sample[k]=w+(table[b][offset+k]-w)*(t-a)
                }
                if (skin?.setBlendShapeWeights(sample)==true) lastFrame=t
            }.onFailure {
                retryAt=frame+10f
                skin=null
                Log.w(TAG,"Opening deformation unavailable for $id",it)
            }
        }'''),
('    private val visuals=', '''    private var morph:Array<FloatArray>?=null
    private var ribbon:Array<FloatArray>?=null
    private var frame=-1f
    fun flushOpeningPose() {
        if (closed || frame<0f) return
        morph?.let { keys -> for(i in 0..17) visuals[i]?.deform(i,frame,keys) }
        if (active) ribbon?.let { keys -> visuals[19]?.deform(19,frame,keys) }
    }

    private val visuals='''),
('GiftFlight(track,pile) to dims','''Triple(GiftFlight(track,pile),dims,
                    baked.optJSONArray("morph")?.let { rows(it,108) } to
                    baked.optJSONArray("ribbon")?.let { rows(it,8) })'''),
('if (!closed) { if (active) flight=data?.first; geometry=data?.second }','''if (!closed) {
                if (active) flight=data?.first
                geometry=data?.second
                morph=data?.third?.first
                ribbon=data?.third?.second
            }'''),
('        visuals[18]!!.show(anim.body)','''        frame=anim.sinceImpact*30f+17f
        visuals[18]!!.show(anim.body)'''),
('        active=false','''        frame=95f
        active=false''')])
edit('content/XmasStageScene.kt',[('            snowballSystem.flushPropPose()','''            snowballSystem.flushPropPose()
            opening.flushOpeningPose()''')])
(AL/'bind.patch').write_text(''.join(patch),encoding='utf8',newline='\n')

