"""Combined 01 and 03 lamp patch for the integration owner. No source files are changed."""
import difflib
from detail_spring import *
from soft_light_patch import REL,CLOCK,RIG


def palette(rows):
    data=[]
    for lamp in rows:
        assert 1<=len(lamp['joints'])<=4
        for b,offset in zip(lamp['joints'],lamp['offsets']):
            data.append('            '+str(b)+'f, '+', '.join(f'{v:.9g}f' for v in offset))
        data+=['            0f, 0f, 0f, 0f, 0f']*(4-len(lamp['joints']))
    return ',\n'.join(data)


def main():
    tree=json.loads((SOFT/'light_binding.json').read_text())['lamps']
    deer=json.loads((NEW/'antler_lights.json').read_text())
    rig=RIG.replace('if (bulbs.size != 15) return','if (bulbs.size != 15 && bulbs.size != 14) return')
    rig=rig.replace('val a=bulbSkin','val a=if (bulbs.size==14) deerSkin else bulbSkin')
    rig=rig.replace('@WEIGHTS@',palette(tree)+'\n        )\n        val deerSkin = floatArrayOf(\n'+palette(deer))
    layout=[dict(radius=b['radius'],xyz=np.round(b['xyz'],8).tolist(),color=np.round(b['color'],6).tolist()) for b in deer]
    rig=rig.replace('        val bulbSkin =','        const val DEER = """'+json.dumps(layout,separators=(',',':'))+'"""\n        val bulbSkin =')
    path=ROOT/REL
    changes=[]
    for name in ['WinterClock.kt','WinterFx.kt','SantaHatRig.kt']:
        src=(path/name).read_text(encoding='utf-8')
        if name=='WinterClock.kt':
            start=src.index('        val rate = ',src.index('fun lightLevel('))
            end=src.index('\n    }',start)
            dst=src[:start]+CLOCK.rstrip()+src[end:]
        if name=='WinterFx.kt':
            dst=src.replace('val entity: Entity, val mats:', 'val entity: Entity, val node: TransformComponent, val mats:')
            dst=dst.replace('private fun makeTree(data: WinterMotion, loader: StageLoad)', 'private fun makeLights(data: WinterMotion, loader: StageLoad, deer: Boolean)')
            dst=dst.replace('val lights=data.tree.getJSONArray("lights")','val lights=if(deer) org.json.JSONArray(DEER) else data.tree.getJSONArray("lights")')
            dst=dst.replace('            val part=Entity()', '            val node=TransformComponent().apply { setPosition(pos) }\n            val part=Entity()')
            dst=dst.replace('components.set(TransformComponent().apply { setPosition(pos) })','components.set(node)')
            dst=dst.replace('Bulb(part,layers)','Bulb(part,node,layers)')
            dst=dst.replace('0->1.08f;1->1.8f;else->3.1f','0->1.10f;1->if(deer) 2.48f else 2.12f;else->if(deer) 5.24f else 4.10f')
            dst=dst.replace('.23f*level','.33f*level').replace('.066f*level','.105f*level')
            dst=dst.replace('        val ornaments=data.tree','        if(deer) return\n        val ornaments=data.tree')
            dst=dst.replace('    private fun makeSnow()',rig+'\n    private fun makeSnow()')
            dst=dst.replace('if (t.id==1) {','if (t.id==1 || t.id==3) {').replace('makeTree(data,loader)','makeLights(data,loader,t.id==3)')
            dst=dst.replace('val level=t.lightLevel(now,i,bulbs.size)','''val level=if(t.id==3) {
                    val phase=(i%7)+(if(i>=7) 1.54f else 0f)
                    val u=.5f+.5f*cos(6.2831853f*((now%1.5f)/1.5f-phase/7f))
                    .045f+.955f*u*u*u
                } else t.lightLevel(now,i,bulbs.size)''')
            assert 'deerSkin =' in dst and 'Bulb(part,node,layers)' in dst and dst.count('makeLights(')==2
        if name=='SantaHatRig.kt':
            line='            val adjusted=hand.adjust('
            dst=src.replace(line,'            if (id==1 || id==3) effects.followLights(rig,data!!.surfaces[id-1].parent)\n'+line)
        assert src!=dst
        changes.extend(difflib.unified_diff(src.splitlines(True),dst.splitlines(True),fromfile='a/'+REL+name,tofile='b/'+REL+name))
    atomic(ROOT/'Tools/HatMotion/light_chase_both.patch',''.join(changes).encode('utf-8'))


if __name__=='__main__':main()
