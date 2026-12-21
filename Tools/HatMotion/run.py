"""From any cwd, python -B Tools/HatMotion/run.py. Inputs are read-only."""
import sys
sys.dont_write_bytecode = True
import json
import hashlib
import numpy as np
from model import Hat, load_trace, TRACE, ROOT, OUT, N
from liner import lining
from drive import solve, FIT


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    trace = load_trace()
    results, info = [], []
    for i, h in enumerate(trace, 1):
        m = Hat(i)
        poses, idx = solve(h, m)
        results.append(poses)
        info.append(dict(id=i, path=m.path.relative_to(ROOT).as_posix(), sha256=m.sha,
                         order=m.order.tolist(), blink=m.blink, triangles=len(m.f),
                         grip=idx, fit=FIT[i-1], nose_vertices=int(m.ruby.sum()),
                         nose_center_m=m.center.tolist() if i == 3 else None))
        print(m.name, m.path.parent.parent.name, 'grip mm', (1000*m.pos[idx]).round(1), flush=True)
    payload = dict(zip(('skin','world','nose'), map(np.stack, zip(*results))))
    for key, a in payload.items():
        assert a.shape == (12, N) + ((12,) if key == 'skin' else ()) + (4, 4)
        assert np.isfinite(a).all() and np.all(a[..., 3, :] == np.array([0,0,0,1]))
        assert np.all(np.linalg.det(a[..., :3, :3]) > .1) and a.dtype == np.float32
    with (OUT/'poses.tmp').open('wb') as stream:
        np.savez(stream, **payload)
    with np.load(OUT/'poses.tmp', allow_pickle=False) as check:
        assert all(np.array_equal(v, check[k]) for k, v in payload.items())
    (OUT/'poses.tmp').replace(OUT/'poses.npz')
    manifest = dict(trace_sha256=hashlib.sha256(TRACE.read_bytes()).hexdigest(),
                    poses_sha256=hashlib.sha256((OUT/'poses.npz').read_bytes()).hexdigest(), hats=info)
    (OUT/'sources.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf8')
    print('Recording data ready:', OUT/'poses.npz', flush=True)
    extra={}
    for i in (5,8):
        extra[f'vertices_{i:02}'],extra[f'faces_{i:02}']=lining(i)
    np.savez(OUT/'liners.npz',**extra)
    from qa import verify
    verify()


if __name__ == '__main__':
    main()
