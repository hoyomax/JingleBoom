"""Publish after checking Blender render, embedded rig and glTF round-trip report."""
import json,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon/thermo_v3'
def emit(i):
    p=next(root.glob(f'{i:02}_*'))
    d=json.loads((p/'validation.json').read_text(encoding='utf8'))
    assert d['roundtrip'] and d['skin_joints']==12 and d['eye_and_rig_match'] and d['animation']=='Blink'
    info={'status':'ready','ready':True,'name':p.name,'glb':p.name+'.glb','blend':p.name+'.blend','units':'m','coordinates':'glTF Y-up local','preview':'hero.png','validation':'validation.json','glb_sha256':d['glb_sha256']}
    files=[info[k] for k in ['glb','blend','preview','validation']]
    if i==6:
        info.update(thermo='thermo.json',liquid='MAT_ThermoRed',start_celsius=0,end_celsius=36)
        assert d['root_only'] and d['liquid_closed'] and d['ice_shells']==2
        files+=['thermo.json','ice.png','thermo.png']
    elif i==1:
        layout=json.loads((p/'layout.json').read_text(encoding='utf8'))
        info.update(layout='layout.json',light_count=len(layout['lights']),ball_count=len(layout['balls']))
        assert len(layout['lights'])==15 and len(layout['balls'])==3
        files+=['layout.json','bare.png','detail.png']+[b['asset'] for b in layout['balls']]
    else:raise ValueError(i)
    info['files']={f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in files}
    assert info['files'][info['glb']]==info['glb_sha256']
    tmp=p/'ready.pending'
    tmp.write_text(json.dumps(info,indent=2),encoding='utf8');tmp.replace(p/'ready.json');print(p.name,'READY',len(files))
if __name__=='__main__':emit(int(sys.argv[1]))
