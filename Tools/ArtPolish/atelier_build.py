import sys,shutil,traceback
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from atelier_mesh import prepare
from atelier_views import *
def make(i,fast):
    sc,o,p=open7(i);folder=OUT7/p.stem
    prepare(o,i)
    print('REBUILT',i,len(o.data.vertices),flush=True)
    folder.mkdir(exist_ok=True)
    view(sc,o,i,'hero')
    if not fast:
        from atelier_export import publish
        report=publish(sc,o,i,p,folder)
    shoot(sc,o,i,folder/'test' if fast else folder,False,fast)
    if not fast:
        from atelier_export import verify
        verify(i,p,folder,report)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    err=[]
    for number in args:
        if not number.isdigit():continue
        try:make(int(number),'fast' in args)
        except Exception:
            traceback.print_exc();err.append(number)
    print('FAILED',err,flush=True)
    if err:raise RuntimeError(err)
