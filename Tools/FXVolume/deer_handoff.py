"""Generate a review-only diff and a single analytic radial texture. Never writes app files."""
import difflib
from antlers import *
folder='app/src/main/java/com/hoyomax/xmasspace/'
changes=[]
def diff(file,*edits):
    src=(ROOT/folder/file).read_text(encoding='utf8')
    new=src
    for old,replace in edits:
        if new.count(old)!=1:raise ValueError((file,old))
        new=new.replace(old,replace)
    changes.extend(difflib.unified_diff(src.splitlines(True),new.splitlines(True),'a/'+folder+file,'b/'+folder+file,n=3))
def make():
    kernel()
    diff('content/XmasStageScene.kt',
     ('hat.updateFromSim(output, loader, postAnimBound, targets)','hat.updateFromSim(output, loader, postAnimBound, targets, playerHeadPos)'))
    diff('spatial/SantaHatRig.kt',
     ('targets: Array<TrackedHead?>\n    ) {','targets: Array<TrackedHead?>,\n        lampViewer: Vector3 = Vector3(0f,1.55f,0f)\n    ) {'),
     ('effects.step(winter,frameTime,posWorld,q,sc,data,loader)','effects.step(winter,frameTime,posWorld,q,sc,data,loader,lampViewer)'))
    diff('spatial/WinterFx.kt',
     ('import kotlin.math.cos','import com.pico.spatial.core.ecs.resource.TextureResource\nimport kotlin.math.cos'),
     ('    private var generation=0','''    private var generation=0
    private var deerGlow: TextureResource? = null
    private fun towardViewer(p: Vector3, q: Quat, viewer: Vector3): Quat {
        // Map the viewer ray into hat space, then rotate +Z to that ray.
        val v=rotateWinter(Quat(-q.x,-q.y,-q.z,q.w), Vector3(viewer.x-p.x,viewer.y-p.y,viewer.z-p.z))
        val len=kotlin.math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z)
        val w=len+v.z
        val n=kotlin.math.sqrt(v.x*v.x+v.y*v.y+w*w)
        return if(n<.000001f) Quat(0f,1f,0f,0f) else Quat(-v.y/n,v.x/n,0f,w/n)
    }'''),
     ('        val unit=MeshResource.createSphere(1f)','''        val unit=if(deer) ProceduralMeshes.createTexturedQuad("deer_glow_$slot",2f,2f)
            else MeshResource.createSphere(1f)'''),
     ('val layers=List(3) { k ->','val layers=List(if(deer) 2 else 3) { k ->'),
     ('val r=radius*when(k){0->1.10f;1->if(deer) 2.48f else 2.12f;else->if(deer) 5.24f else 4.10f}', '''val r=if(deer) radius*(if(k==0) 2.026f else 6.72f)
                    else radius*when(k){0->1.10f;1->2.12f;else->4.10f}'''),
     ('components.set(TransformComponent().apply{ setScaleVector(Vector3(r,r,r)) })','''components.set(TransformComponent().apply {
                        if(deer) setPosition(Vector3(0f,0f,1.16f*radius))
                        setScaleVector(Vector3(r,r,r))
                    })'''),
     ('        if(deer) return','''        if(deer) {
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
        }'''),
     ('sc: Float, data: WinterMotion, loader: StageLoad) {','sc: Float, data: WinterMotion, loader: StageLoad, viewer: Vector3) {'),
     ('if(tree==null) makeLights(data,loader,t.id==3)','''if(tree==null) makeLights(data,loader,t.id==3)
            val facing=if(t.id==3) towardViewer(p,q,viewer) else null'''),
     ('val on=level>.012f','val on=level>.012f && (t.id!=3 || deerGlow!=null)'),
     ('                if (on) {\n                    bulb.mats[0].setOpacity(.88f*level)','''                if (on && facing!=null) {
                    bulb.node.setQuaternion(facing)
                    bulb.mats[0].setOpacity(.91f*level)
                    bulb.mats[1].setOpacity(.98f*level)
                } else if(on) {
                    bulb.mats[0].setOpacity(.88f*level)'''),
     ('        tree?.destroy(); tree=null','        tree?.destroy(); tree=null\n        deerGlow?.close(); deerGlow=null'))
    (DEER/'soft.patch').write_text(''.join(changes),encoding='utf8',newline='\n')
    print(len(changes),'lines')
if __name__=='__main__':make()
