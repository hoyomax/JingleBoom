"""Mapping of the native 90 Hz trace to each of the twelve authored rigs."""
import numpy as np
from model import N, DT, affine, rot, head
from geometry import point_distance_sq, visible, components

# x, y, z placement of the GLB origin relative to the tracking anchor (mm), uniform worn fit.
# Sock's cuff is offset to -X. Beret slopes down in front. Apple has a raised band.
FIT = [
    (0, -9, 0, 1.), (0, -8, 0, 1.045), (0, -6, 5, 1.02),
    (0, -10, 0, 1.), (0, -7, 0, 1.02), (0, -8, 2, 1.),
    (0, -5, -8, 1.05), (0, -4, -3, 1.065), (0, -19, 0, 1.),
    (0, -4, 1, 1.06), (35, -8, 0, 1.), (0, -8, 0, 1.02)
]
SOFT = [0.6, 0.22, 0.42, 0.68, 0.36, 0.18, 0.48, 0.12, 0.22, 0.10, 0.86, 0.12]
IDENTITY = np.broadcast_to(np.eye(4), (N, 4, 4)).copy()


def smooth(x):
    x = x.clip(0., 1.)
    return x*x*(3-2*x)


def spring(target, freq, damping):
    """Substepped, semi-implicit damped response, stable for 90 Hz samples."""
    om = 2*np.pi*freq
    y = target[0].copy()
    dy = np.zeros_like(y)
    out = np.zeros_like(target)
    for k, v in enumerate(target):
        for _ in range(3):
            dy += (om*om*(v-y) - 2*damping*om*dy) * (DT/3)
            y += dy * (DT/3)
        out[k] = y
    return out


def vector_rotation(a):
    """Rotation vector -> SO(3), including the zero-angle case."""
    half = np.linalg.norm(a, axis=-1, keepdims=True) * .5
    return rot(np.concatenate((a * (.5*np.sinc(half/np.pi)), np.cos(half)), axis=-1))


def native(h, m):
    """Baseline equivalent of LiveMRPlayer.glb_loader, before new fit or dynamics."""
    d = h[:, 28:112].reshape(N, 12, 7)
    transforms = np.empty((N, 12, 4, 4))
    for j, parent in enumerate(m.parent):
        transforms[:, j] = affine(rot(d[:, j, 3:]), d[:, j, :3], m.pivot[j])
        if parent >= 0:
            transforms[:, j] = transforms[:, parent] @ transforms[:, j]
    return (m.globals_to_skin(transforms @ m.bind),
            affine(rot(h[:, 22:26])*h[:, 26, None, None], h[:, 19:22]), IDENTITY)


def trajectory(h):
    # The fixture provides a known, noise-free head pose. Cancel worn tracking delay
    # without damping the head a second time. Do not predict live device precision.
    target = head(h)
    R = rot(h[:, 22:26])
    p = h[:, 19:22].copy()
    worn = h[:, 16] == 3
    R[worn] = target[worn, :3, :3]
    p[worn] = target[worn, :3, 3]
    return p, R


def response(h, m, p, R):
    i = m.i
    soft = SOFT[i-1]
    d = h[:, 28:112].reshape(N, 12, 7)
    rv = d[:, :, 3:6] * 2
    dp = d[:, :, :3]
    # Local tangential acceleration includes lateral motion and rotation about the cuff.
    crown = p + .17*R[:, :, 1]
    acc = np.gradient(np.gradient(crown, DT, axis=0), DT, axis=0)
    local = np.einsum('fji,fj->fi', R, acc)
    gravity = -9.81 * R[:, 1, :]
    force = gravity - local
    force[:, 1] += 9.81
    # Smooth saturation prevents one-sample velocity discontinuities exciting the rig.
    force = 12*np.tanh(force/12)
    bend = np.stack([force[:, 2], -.12*force[:, 0], -force[:, 0]], 1)
    fast = spring(bend, 4.9, .55)
    slow = spring(bend, 2.55, .4)
    swing = spring(bend, 1.9, .38)
    lift = spring(force[:, 1], 3.75, .41)
    wiggle = spring(force[:, 1], 5.4, .37)
    # Canonical global transforms. Each pivot is in armature rest space. Composing the
    # conjugated delta with the parent is equivalent to FK in the rest joint frame.
    S = np.empty((N, 12, 4, 4))
    def joint(j, gain, extra=0., dy=0., limit=.17, shift=None, pivot=None):
        angles = gain*rv[:, j] + extra
        angles *= np.minimum(1., limit/np.maximum(1.e-8, np.linalg.norm(angles, axis=1)))[:, None]
        move = dp[:, j]*gain
        move[:, 1] += dy
        if shift is not None:
            move += shift
        delta = affine(vector_rotation(angles), move, m.pivot[j] if pivot is None else pivot)
        S[:, j] = S[:, m.parent[j]] @ delta if j else delta
    joint(0, soft*.23, fast*(.00065 + .0012*soft), .00011*wiggle, .023)
    for j in range(1, 5):
        joint(j, soft*.22 if i not in (3, 8, 9, 10, 12) else .014, limit=.075)
    for j in range(5, 12):
        joint(j, 0.)
    if i == 1:  # Continuous tree flex, star and its eyes on the same rigid pivot.
        for j in range(5, 11):
            joint(j, .045, (.0028*fast + (j-5)*.0007*slow), .00007*lift, .043)
        joint(11, .15, .021*swing + .005*fast, .00017*lift, .28)
    elif i == 2:  # Keep the top hat stiff, damp the melting snowman from its base.
        for j in range(6, 12):
            k = [0.08, .18, .27, .27, .13, .07][j-6]
            joint(j, .09*k, (.021*slow+.008*fast)*k, .0012*lift*k, .20*k)
    elif i == 3:  # Antlers are left/right branches. Each hanging stocking lags its horn.
        for j, sign in [(5, -1), (8, 1)]:
            joint(j, .035, fast*.009 + wiggle[:, None]*[0., 0., -.004*sign], limit=.098)
            joint(j+1, .012, slow*.002, limit=.032)
            pendulum = spring(bend, 2.22+.12*sign, .41)
            joint(j+2, .028, -pendulum*[.051, .01, .018], limit=.30, pivot=np.array([sign*.163,.210,.002]))
        joint(11, 0.)
    elif i == 4:  # Soft cookie head; candy and hands remain rigid at the shoulders.
        joint(5, .043, .008*fast, .00054*lift, .065)
        for j, sign in [(6, -1), (7, 1)]:
            joint(j, .055, fast*.012 + lift[:, None]*[.013, 0, .018*sign], limit=.22)
        for j in (8, 9, 10, 11):
            joint(j, .018, .019*spring(bend, 3.4+.26*(j-8), .35), .00029*wiggle, .14)
    elif i == 5:  # Hook and syrup share the base, candy swings at the hook.
        for j in range(5, 11):
            joint(j, .013, fast*.0017, limit=.019)
        joint(11, 0., -swing*[.044, .017, .016], limit=.25)
    elif i == 6:  # Ice is weighted to root. Only tail_01 has any secondary influence.
        for j in range(5, 12):
            joint(j, .042, .004*fast if j < 9 else 0., limit=.038)
    elif i == 7:  # Separate shell and striker per bell. Keep the two bells apart.
        joint(7, .009, fast*.0014, limit=.02)
        for j, sign in [(8, -1), (10, 1)]:
            axis = spring(bend, 2.65+sign*.18, .39)
            tilt = -axis*[.021, .004, .028]
            tilt[:, 2] = sign*np.maximum(-.035, tilt[:, 2]*sign)
            joint(j, .019, tilt, limit=.19)
            joint(j+1, .01, (axis-fast)*[.027, .01, .032], limit=.145)
    elif i == 8:  # Distribute axial compression across the spring. Lid follows rigidly.
        travel = .0021*spring(force[:, 1], 3.65, .29)
        travel = travel.clip(-.019, .022)
        for j in range(5, 9):
            joint(j, .009, .0046*slow, .25*travel, .036)
        joint(9, .008, .003*fast, limit=.031)
        joint(10, 0.)
        # There is a real air gap underneath the exported knot. Rest the knot just
        # inside the sloped lid, using the measured underside and upper planes.
        joint(11, .012, .009*slow, limit=.07, shift=np.array([.0047,-.0226,.0004]),
              pivot=np.array([-.028,.296,.007]))
    elif i == 9:  # Wood and bow vs worm with a flexible neck.
        joint(6, .022, .004*fast, limit=.05)
        joint(7, .015, .002*fast, limit=.025)
        for j in range(8, 12):
            joint(j, .018, .009*fast + .004*slow, .00016*lift, .092)
    elif i == 10:  # Preserve sphere. Only the metal loop should swivel.
        joint(11, .022, .027*slow, limit=.19)
    elif i == 11:
        for j, k in enumerate([.11, .18, .23, .18, .15, .09, .06], 5):
            joint(j, .026, k*(fast*.012+slow*.024+swing*.012), k*.001*lift, k*.29)
    elif i == 12:
        for j, sign in [(5, -1), (8, 1)]:
            # Different damping left/right, opposite kicks on vertical impact.
            kicks = spring(force[:, 1], 3.8+.55*sign, .32)
            joint(j, .026, .008*fast + kicks[:, None]*[.009*sign, 0, .005*sign], limit=.105)
            joint(j+1, .034, .016*slow + kicks[:, None]*[.012*sign, 0, -.009*sign], limit=.175)
            joint(j+2, .034, -.011*slow, limit=.108)
        joint(11, 0.)
    nose = IDENTITY
    if i == 3:
        # Nose attached at its inner side. Preserve volume when compressed along its normal.
        normal = np.array([-.44, -.10, .892])
        normal /= np.linalg.norm(normal)
        stretch = (.018*spring(force @ normal, 4.25, .25) + .013*wiggle).clip(-.18, .20)
        long = 1+stretch
        short = 1/np.sqrt(long)
        scale = short[:, None, None]*np.eye(3)+(long-short)[:, None, None]*np.outer(normal, normal)
        Rn = vector_rotation(-.029*spring(bend, 3.6, .30))
        nose = affine(Rn @ scale, (.00052*spring(force, 4.25, .29)), m.center-.011*normal)
    return S, nose


def grab_vertex(m):
    # Prefer an accessible ridge, close to the native capture point. Score both finger
    # pads and two short segments leading to the palm, not just the nearest interior point.
    v = m.pos*1000
    wanted = np.array([44, 156, 40])
    dist = np.linalg.norm(v-wanted, axis=1)
    mask = ((m.mat == m.mat[0]) | (m.i==6)) & (v[:, 0]>0) & (v[:, 1]>90)
    if m.i in (1, 2, 8):
        mask &= np.isin(np.arange(len(v)), m.f[components(m)[0]])
    _, uniq = np.unique(v.round(3), axis=0, return_index=True)
    candidates = uniq[mask[uniq]]
    tris = v[m.f]
    for ray in ([1,.38,.04],[.15,.08,1],[1,.09,.02]):
        ok = visible(v[candidates], ray, tris)
        if np.sum(ok)>4:
            candidates = candidates[ok]
    candidates = candidates[dist[candidates].argsort()[:140]]
    lo = tris.min(1)
    hi = tris.max(1)
    off = np.array([1, 3.84, -7.018])
    offsets = np.array([off, -off, off+[11, 7, -3], -off+[11, 2, 3],
                        off+[25, 14, -8], -off+[25, 6, 7]])
    costs = []
    for idx in candidates:
        nearby = tris[((hi>v[idx]-32)&(lo<v[idx]+44)).all(1)] - v[idx]
        d = np.sqrt(point_distance_sq(offsets[:, None], nearby[None]).min(1))
        costs.append(dist[idx] + 10*np.maximum(0., np.array([7,7,10,10,14,14])-d).sum())
    return int(candidates[np.argmin(costs)])


def solve(h, m):
    p, R = trajectory(h)
    S, nose = response(h, m, p, R)
    from acting import perform
    perform(m, h, S, nose)
    held, flight, worn = [int(np.flatnonzero(h[:, 16] == state)[0]) for state in (1, 2, 3)]
    f = np.arange(N)
    seat = smooth((f-flight)/(worn-flight))
    fit = np.array(FIT[m.i-1])
    scale = h[:, 26]*(1+seat*(fit[3]-1))
    A = R*scale[:, None, None]
    # Pin a real vertex after LBS. Carry the tray correction through the catch, taper
    # it into the ballistic trajectory after release, then place the cuff in head space.
    idx = grab_vertex(m)
    pinch = (np.einsum('fjab,j,b->fa', S[:, :, :3], m.w[idx], np.r_[m.pos[idx], 1.]))
    correction = h[:, 8:11] - p - np.einsum('fij,fj->fi', A, pinch)
    correction[:held] = correction[held]
    correction[flight:] = correction[flight-1]
    correction *= (1-smooth((f-flight+1)/24))[:, None]
    p += correction + (R @ (fit[:3]*.001))*seat[:, None]
    return (m.globals_to_skin(S @ m.bind), affine(A, p).astype('<f4'), nose.astype('<f4')), idx
