"""HatLab's column-vector metrical coordinate convention. No engine or GUI required."""
import hashlib
import json
from pathlib import Path
import struct
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/HatMotion"
ASSETS = ROOT / "output/christmas_hats_v2_cartoon"
TRACE = ROOT / "output/HatLab/_work/native.f32"
BONES = ("hat_root brim_front brim_back brim_left brim_right crown_01 crown_02 "
         "crown_03 tail_01 tail_02 tail_03 pom_pom").split()
DT = 1 / 90
N = 540
XYZ = slice(0, 3)


def load_trace():
    t = np.fromfile(TRACE, '<f4').reshape(12, N, 120)
    assert np.isfinite(t).all()
    assert np.allclose(t[:, :, 0], np.arange(N) * DT, atol=1e-6)
    for h in t:
        assert np.array_equal(h[np.r_[True, np.diff(h[:, 16]) != 0], 16], [0, 1, 2, 3])
    return t.astype(float)


def source(i):
    folder, = (ASSETS / 'eye_studio_v1').glob(f'{i:02d}_*')
    for variant in ['finish_v2', 'eye_studio_v1']:
        d = ASSETS / variant / folder.name
        files = list(d.glob('*.glb'))
        if files:
            return max(files, key=lambda x: (x.stem == folder.name, x.stat().st_mtime_ns))
    raise FileNotFoundError(folder)


def rot(q):
    q = np.asarray(q, float)
    x, y, z, w = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0)
    return np.stack([1-2*y*y-2*z*z, 2*(x*y-z*w), 2*(x*z+y*w),
                     2*(x*y+z*w), 1-2*x*x-2*z*z, 2*(y*z-x*w),
                     2*(x*z-y*w), 2*(y*z+x*w), 1-2*x*x-2*y*y], -1).reshape(*q.shape[:-1], 3, 3)


def affine(R, t=0, pivot=None):
    a = np.zeros((*R.shape[:-2], 4, 4))
    a[..., :3, :3] = R
    a[..., :3, 3] = t
    if pivot is not None:
        a[..., :3, 3] += pivot - R @ pivot
    a[..., 3, 3] = 1.
    return a


def head(h):
    return affine(rot(h[:, 4:8]), h[:, 1:4])


def read_glb(path):
    b = path.read_bytes()
    magic, ver, total, js, tag = struct.unpack_from('<4sIII4s', b)
    if (magic, ver, total, tag) != (b'glTF', 2, len(b), b'JSON'):
        raise ValueError(f'Invalid/incomplete file: {path}')
    g = json.loads(b[20:20+js])
    blob = memoryview(b)[28+js:]
    types = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}

    def values(obj, dtype, n, width):
        dt = np.dtype(types[dtype])
        if 'bufferView' not in obj:
            return np.zeros((n, width), dt)
        v = g['bufferViews'][obj['bufferView']]
        offset = v.get('byteOffset', 0) + obj.get('byteOffset', 0)
        return np.ndarray((n, width), dt, blob, offset,
                          (v.get('byteStride', dt.itemsize*width), dt.itemsize)).copy()

    def read(idx):
        acc = g['accessors'][idx]
        n = acc['count']
        ct = acc['componentType']
        d = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[acc['type']]
        a = values(acc, ct, n, d)
        if 'sparse' in acc:
            s = acc['sparse']
            it = s['indices']
            slots = values(it, it['componentType'], s['count'], 1).ravel()
            a[slots] = values(s['values'], ct, s['count'], d)
        if acc.get('normalized'):
            a = np.maximum(-1., a / np.iinfo(a.dtype).max)
        if d == 16:
            return a.reshape(n, 4, 4).transpose(0, 2, 1)
        return a.ravel() if d == 1 else a
    return g, read, hashlib.sha256(b).hexdigest()


class Hat:
    """Use canonical order internally. Convert back to GLB slot order only at the boundary."""
    def __init__(self, i, path=None):
        self.i = i
        self.path = source(i) if path is None else Path(path)
        g, read, self.sha = read_glb(self.path)
        self.name = self.path.parent.name
        s, = g['skins']
        nodes = g['nodes']
        self.order = np.array([BONES.index(nodes[j]['name']) for j in s['joints']])
        assert sorted(self.order) == list(range(12))
        self.inv = read(s['inverseBindMatrices'])[self.order.argsort()].astype(float)
        self.bind = np.linalg.inv(self.inv)
        self.pivot = self.bind[:, :3, 3]
        self.parent = np.full(12, -1, int)
        node_to_bone = dict(zip(s['joints'], self.order))
        for j, c in node_to_bone.items():
            for child in nodes[j].get('children', []):
                if child in node_to_bone:
                    self.parent[node_to_bone[child]] = c
        assert self.parent[0] == -1 and (self.parent[1:] >= 0).all()
        assert (self.parent < np.arange(12)).all(), self.parent
        tracks = {}
        self.blink = []
        for anim in g.get('animations', []):
            for ch in anim['channels']:
                if ch['target']['path'] != 'weights':
                    continue
                sm = anim['samplers'][ch['sampler']]
                assert sm.get('interpolation', 'LINEAR') == 'LINEAR'
                t = read(sm['input'])
                y = read(sm['output']).reshape(len(t), -1)
                # As in the recording, the original four-second action loops on its source clock.
                tracks[ch['target']['node']] = np.stack(
                    [np.interp(np.arange(N)*DT % t[-1], t, z) for z in y.T], axis=1)
                self.blink.append([anim.get('name', ''), float(t[-1]), y.shape[1]])
        self.morph = []
        verts, weights, faces, mats = [], [], [], []
        offset = 0
        for idx, node in enumerate(nodes):
            if 'mesh' not in node:
                continue
            if node.get('skin') != 0:
                raise ValueError('Expected a skinned mesh on skin 0')
            for prim in g['meshes'][node['mesh']]['primitives']:
                attrs = prim['attributes']
                pos = read(attrs['POSITION'])
                j = self.order[read(attrs['JOINTS_0'])]
                w = read(attrs['WEIGHTS_0'])
                assert 'JOINTS_1' not in attrs and prim.get('mode', 4) == 4
                verts.append(pos)
                weights.append((np.eye(12)[j] * w[..., None]).sum(1))
                faces.append(read(prim['indices']).astype(int).reshape(-1, 3)+offset)
                mats.extend([g['materials'][prim['material']]['name']]*len(pos))
                if idx in tracks:
                    for target, v in zip(prim['targets'], tracks[idx].T, strict=True):
                        if 'POSITION' in target:
                            dp = read(target['POSITION'])
                            keep = np.flatnonzero(np.any(dp, axis=1))
                            if len(keep):
                                self.morph.append((keep+offset, v, dp[keep]))
                offset += len(pos)
        self.pos = np.vstack(verts).astype(float)
        self.w = np.vstack(weights)
        self.weight_error = float(abs(self.w.sum(1)-1).max())
        assert self.weight_error < 1.e-3 and np.min(self.w) >= 0
        self.w /= self.w.sum(1, keepdims=True)
        self.f = np.vstack(faces)
        self.mat = np.array(mats)
        self.ruby = np.char.startswith(self.mat, 'MAT_RubyNose')
        self.center = (self.pos[self.ruby].min(0)+self.pos[self.ruby].max(0))*.5 if self.ruby.any() else np.array([-.055, .064, .103])

    def globals_to_skin(self, global_poses):
        return (global_poses @ self.inv)[:, self.order].astype('<f4')

    def deform(self, skin, nose=None):
        """All frames and vertices, with sparse morph weights and pre-skin nose transform."""
        # Base LBS, expressed as a small dense matrix product without per-frame vertex palettes.
        w = self.w[:, self.order].astype('f')
        p = np.column_stack([self.pos, np.ones(len(w))]).astype('f')
        base = (p[:, None, :] * w[:, :, None]).reshape(len(w), 48)
        palette = skin[:, :, :3, :].astype('f').transpose(0, 2, 1, 3).reshape(-1, 48)
        out = (palette @ base.T).reshape(len(skin), 3, len(w)).transpose(0, 2, 1).copy()
        def add(ids, dp):
            for k in np.flatnonzero(w[ids].max(0)):
                out[:, ids] += (dp @ skin[:, k, :3, :3].transpose(0, 2, 1)) * w[ids, k, None]
        for ids, v, dp in self.morph:
            add(ids, v[:, None, None] * dp)
        if nose is not None and self.ruby.any():
            q = self.pos[self.ruby]
            add(self.ruby, q @ nose[:, :3, :3].transpose(0, 2, 1) + nose[:, None, :3, 3] - q)
        return out
