"""Narrow-phase geometry for digital fitting. Meters unless the caller passes millimeters."""
import numpy as np


def visible(origins, direction, tris, eps=0.2):
    """Parallel rays to wrist or camera. Reject interior grip candidates, including cavities."""
    normal = np.array(direction, float)
    normal /= np.linalg.norm(normal)
    x = np.cross([0, 1, 0], normal)
    x /= np.linalg.norm(x)
    proj = np.stack([x, np.cross(normal, x), normal], axis=1)
    q = origins @ proj
    t = tris @ proj
    lo = t.min(1)
    hi = t.max(1)
    a, b, c = t.transpose(1, 0, 2)
    ab = b-a
    ac = c-a
    det = ab[:, 0]*ac[:, 1] - ab[:, 1]*ac[:, 0]
    good = np.ones(len(q), bool)
    for j, (u, v, z) in enumerate(q):
        ids = np.where((lo[:, 0] <= u) & (hi[:, 0] >= u) &
                       (lo[:, 1] <= v) & (hi[:, 1] >= v) & (hi[:, 2] > z+eps) &
                       (np.abs(det)>1e-10))[0]
        if not len(ids):
            continue
        dx, dy = u-a[ids, 0], v-a[ids, 1]
        r = (dx*ac[ids, 1]-dy*ac[ids, 0])/det[ids]
        s = (dy*ab[ids, 0]-dx*ab[ids, 1])/det[ids]
        hit = a[ids, 2]+r*ab[ids, 2]+s*ac[ids, 2]
        good[j] = not np.any((r >= -1.e-8) & (s >= -1.e-8) & (r+s <= 1+1.e-8) & (hit > z+eps))
    return good


def dot(a, b):
    return np.sum(a*b, axis=-1)


def point_distance_sq(q, t):
    """Point to triangle, including segments and degenerate triangles. Broadcastable."""
    a, b, c = np.moveaxis(t, -2, 0)
    ab, ac, bc = b-a, c-a, c-b
    aq, bq = q-a, q-b
    n = np.cross(ab, ac)
    nn = dot(n, n)
    inside = ((dot(np.cross(ab, aq), n) >= 0) & (dot(np.cross(bc, bq), n) >= 0)
              & (dot(np.cross(aq, ac), n) >= 0) & (nn > 1.e-24))
    plane = dot(aq, n)**2/np.maximum(nn, 1.e-28)
    def seg(e, v):
        s = (dot(e, v)/np.maximum(dot(e, e), 1.e-24)).clip(0, 1)
        w = v - s[..., None]*e
        return dot(w, w)
    edges = np.minimum(seg(ab, aq), np.minimum(seg(ac, aq), seg(bc, bq)))
    return np.where(inside, plane, edges)


def components(m):
    """Weld coincident seam vertices for the audit only, preserving real mesh data."""
    uniq, group = np.unique(m.pos.round(5), axis=0, return_inverse=True)
    group = group.ravel()
    faces = group[m.f]
    a, b = faces.ravel(), np.roll(faces, 1, axis=1).ravel()
    roots = np.arange(len(uniq))
    while True:
        old = roots.copy()
        np.minimum.at(roots, a, roots[b])
        roots = roots[roots]
        if np.array_equal(old, roots):
            break
    labels = roots[faces[:, 0]]
    ids, count = np.unique(labels, return_counts=True)
    return [np.where(labels == j)[0] for j in ids[count.argsort()[::-1]]]
