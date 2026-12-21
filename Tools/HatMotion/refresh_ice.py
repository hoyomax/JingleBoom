"""One command after 02 publishes the v4 art. Do not write the marker early."""
import sys
sys.dont_write_bytecode=True
import json
from datetime import datetime
from thermo_v3 import V4,ICE,liquid,gauge
from export_v3 import DEST,ZERO,sha,sock_path
from pack_v3 import bank,assemble,atomic
from record_v3 import V3Studio,render
from gaze_v3 import generate,build,GAZE
from qa_v3 import audit,load_trace
from delivery_v3 import report


def refresh():
    if ICE!=V4:
        raise SystemExit('Awaiting 02 ice_v4/06_frozen_ice/ready.json')
    assert gauge()[3]==40
    knit_only='--sock-only' in sys.argv
    if knit_only:
        assert sock_path() is not None
        assert json.loads((DEST/'runtime.json').read_text())['input_sha256']==sha(ICE/ZERO)
    else:
        liquid()
    s=V3Studio()
    if not knit_only:
        render(s,6)
        render(s,6,True)
    knit=sock_path()
    if knit:
        render(s,11)
    if knit_only:
        meta=json.loads((GAZE/'meta.json').read_text())
        meta[10]=build(11)
        atomic(GAZE/'meta.json',json.dumps(meta,indent=2).encode('utf8'))
    else:
        generate()
    bank()
    assemble()
    if not knit_only:
        audit(6,load_trace()[5])
    if knit:
        audit(11,load_trace()[10])
    report()
    mark(knit)


def mark(knit):
    files=[ZERO,'gaze/hat_6.glb','gaze/meta.json','runtime.json','06.mp4','close06.mp4','HatMotion_72s.mp4',
           'screen06.npy','screen.npy','pose06.npz','local.npy','base.npy','grip.npy','look.npy','fit.json',
           'temperature.npy','temperature_close.npy','detail.json','QA.md']
    files+=['gaze/hat_11.glb','11.mp4','screen11.npy','pose11.npz']
    files+=['fear.npy','nose.npy','lights.npy','chimney.npy','kicks.json','close08.mp4','reaction.mp4']
    if (DEST/'grip_test.mp4').exists():
        files+=['grip_test.mp4','grip_test.json']
    meta=dict(ready=True,created=datetime.now().isoformat(timespec='seconds'),max_celsius=40,end_celsius=36,
              knit_v4=bool(knit),knit_source_sha256=sha(knit) if knit else None,
              input_sha256=sha(ICE/ZERO),files={k:sha(DEST/k) for k in files})
    atomic(DEST/'ice_v4_ready.json',json.dumps(meta,indent=2).encode('utf8'))


if __name__=='__main__':
    refresh()
