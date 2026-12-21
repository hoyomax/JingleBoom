"""Rebuild V3 from immutable captured data. This never runs the old run.py."""
import sys
sys.dont_write_bytecode=True
import subprocess
from pathlib import Path
from export_v3 import TREE,DEST,gift,sock_path
from thermo_v3 import liquid,V4,ICE
from record_v3 import V3Studio,render
from reaction_v3 import bank as fear
from gaze_v3 import generate
from pack_v3 import bank,assemble
from qa_v3 import audit,load_trace
from delivery_v3 import report
from refresh_ice import mark


def complete():
    assert ICE==V4 and (TREE/'ready.json').is_file()
    knit=sock_path()
    gift()
    liquid()
    generate()
    fear()
    trace=load_trace()
    studio=V3Studio()
    for i in range(1,13):
        render(studio,i)
        if i in (6,8):
            render(studio,i,True)
        audit(i,trace[i-1])
    bank()
    assemble()
    for script in ['reaction_close.py','grip_v3.py']:
        if script=='grip_v3.py' and not (DEST/'live_grips.f32').exists():
            continue
        subprocess.run([sys.executable,'-B','-X','utf8',str(Path(__file__).with_name(script))],check=True)
    report()
    mark(knit)


if __name__=='__main__':
    complete()
