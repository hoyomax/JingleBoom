"""Generate a handoff patch only. This process never writes to the app or the device."""
from soft_pass import *
from soft_lights import L,level
from model import ROOT
import difflib

REL='app/src/main/java/com/hoyomax/xmasspace/spatial/'
CLOCK="""        if (count < 1) return 0f
        // Two chases share a wire, so the near side no longer goes dark for a whole turn.
        val half = count * .5f
        var phase = ((now % 2.8f) * count / 2.8f - index + count) % half
        val rise = 1.55f
        if (phase > half - rise) phase -= half
        val u = (if (phase < 0f) 1f + phase / rise else 1f - phase / 3.5f).coerceIn(0f, 1f)
        return (.045f + .955f * u * u * (3f - 2f * u)).coerceIn(.045f, 1f)
"""

RIG="""
    private val treeBones = IntArray(12)
    private val treeFrame = FloatArray(12*12)
    private val jointFrame = FloatArray(12)

    // Parent-first current joint transforms. No intermediate object per lamp influence.
    fun followLights(rig: HatSkeletonBinding.Ready, parent: IntArray) {
        if (bulbs.size != 15) return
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
        val a=bulbSkin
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
        val bulbSkin = floatArrayOf(
@WEIGHTS@
        )
    }
"""


def records():
    m=model(1)
    rows=[]
    z=np.load(SOFT/'pose01.npz')
    v=m.deform(z['skin'])
    glob=z['skin'][:,np.argsort(m.order)]@m.bind
    err=[]
    mismatch=[]
    for spec in L:
        pt=np.array(spec['xyz'])
        ids=np.flatnonzero(abs(np.linalg.norm(m.pos-pt,axis=1)-spec['radius'])<.000005)
        assert len(ids)==6 and np.ptp(m.w[ids],axis=0).max()<1.e-7
        w=m.w[ids[0]]
        ix=np.flatnonzero(w)
        assert len(ix)==4
        bind=(m.inv[ix]@np.r_[pt,1])*w[ix,None]
        bind=bind.astype('f')
        pos=np.einsum('fbij,bj->fi',glob[:,ix,:3,:].astype('f'),bind)
        truth=v[:,ids].mean(1)
        err.extend(np.linalg.norm(pos-truth,axis=1))
        mismatch.extend(np.linalg.norm(truth-pt,axis=1))
        rows.append(dict(spec,joints=ix.tolist(),offsets=bind.tolist()))
    assert max(err)<.000001
    gains=np.array([level(i/30) for i in range(180)])*np.sqrt(np.load(SOFT/'lights.npy')[:,:,3])
    assert np.min(np.max(gains,1))>.25
    info=dict(lamps=rows,max_fixed_error_mm=float(max(mismatch)*1e3),
              max_skin_error_mm=float(max(err)*1e3),min_visible_peak=float(np.min(np.max(gains,1))),
              model_sha256=m.sha)
    atomic(SOFT/'light_binding.json',json.dumps(info,indent=2).encode())
    print('bulbs', {k:v for k,v in info.items() if k!='lamps'})
    return rows


def main():
    rows=records()
    data=[]
    for lamp in rows:
        for b,offset in zip(lamp['joints'],lamp['offsets']):
            data.append('            '+str(b)+'f, '+', '.join(f'{v:.9g}f' for v in offset))
    path=ROOT/REL
    patch=[]
    for name in ['WinterClock.kt','WinterFx.kt','SantaHatRig.kt']:
        src=(path/name).read_text(encoding='utf-8')
        if name=='WinterClock.kt':
            start=src.index('        val rate = ',src.index('fun lightLevel('))
            end=src.index('\n    }',start)
            dst=src[:start]+CLOCK.rstrip()+src[end:]
        if name=='WinterFx.kt':
            dst=src.replace('val entity: Entity, val mats:', 'val entity: Entity, val node: TransformComponent, val mats:')
            dst=dst.replace('            val part=Entity()', '            val node=TransformComponent().apply { setPosition(pos) }\n            val part=Entity()')
            dst=dst.replace('components.set(TransformComponent().apply { setPosition(pos) })','components.set(node)')
            dst=dst.replace('Bulb(part,layers)','Bulb(part,node,layers)')
            dst=dst.replace('0->1.08f;1->1.8f;else->3.1f','0->1.10f;1->2.12f;else->4.10f')
            dst=dst.replace('.23f*level','.33f*level').replace('.066f*level','.105f*level')
            dst=dst.replace('    private fun makeSnow()',RIG.replace('@WEIGHTS@',',\n'.join(data))+'\n    private fun makeSnow()')
            assert 'bulbSkin =' in dst and 'Bulb(part,node,layers)' in dst
        if name=='SantaHatRig.kt':
            line='            val adjusted=hand.adjust('
            dst=src.replace(line,'            if (id==1) effects.followLights(rig,data!!.surfaces[0].parent)\n'+line)
        assert src!=dst
        patch.extend(difflib.unified_diff(src.splitlines(True),dst.splitlines(True),fromfile='a/'+REL+name,tofile='b/'+REL+name))
    atomic(ROOT/'Tools/HatMotion/light_chase.patch',''.join(patch).encode('utf-8'))


if __name__=='__main__':
    main()
