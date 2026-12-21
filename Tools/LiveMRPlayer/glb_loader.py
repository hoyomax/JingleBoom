"""
Lightweight zero-dependency glTF 2.0 (.glb) skinned mesh & 12-bone skeleton loader
for real-time OpenGL 3.3 GPU skinning of `app/src/main/assets/santa_hat.glb`.
"""

import json
import struct
from pathlib import Path
import numpy as np

BONE_NAMES = [
    "hat_root",
    "brim_front", "brim_back", "brim_left", "brim_right",
    "crown_01", "crown_02", "crown_03",
    "tail_01", "tail_02", "tail_03", "pom_pom",
]

COMPONENT_DTYPE = {
    5120: np.int8,
    5121: np.uint8,
    5122: np.int16,
    5123: np.uint16,
    5125: np.uint32,
    5126: np.float32,
}
TYPE_COMPONENTS = {
    "SCALAR": 1,
    "VEC2": 2,
    "VEC3": 3,
    "VEC4": 4,
    "MAT4": 16,
}


def quat_xyzw_to_mat4(q) -> np.ndarray:
    x, y, z, w = float(q[0]), float(q[1]), float(q[2]), float(q[3])
    n = (x * x + y * y + z * z + w * w) ** 0.5
    if n > 1e-8:
        x /= n; y /= n; z /= n; w /= n
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    return np.array([
        [1.0 - 2.0 * (yy + zz), 2.0 * (xy - wz),       2.0 * (xz + wy),       0.0],
        [2.0 * (xy + wz),       1.0 - 2.0 * (xx + zz), 2.0 * (yz - wx),       0.0],
        [2.0 * (xz - wy),       2.0 * (yz + wx),       1.0 - 2.0 * (xx + yy), 0.0],
        [0.0,                   0.0,                   0.0,                   1.0],
    ], dtype=np.float32)


def mul_quat_xyzw(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def trs_to_mat4(t, q_xyzw, s) -> np.ndarray:
    m = quat_xyzw_to_mat4(q_xyzw)
    m[0, 0] *= s[0]; m[1, 0] *= s[0]; m[2, 0] *= s[0]
    m[0, 1] *= s[1]; m[1, 1] *= s[1]; m[2, 1] *= s[1]
    m[0, 2] *= s[2]; m[1, 2] *= s[2]; m[2, 2] *= s[2]
    m[0, 3] = t[0];  m[1, 3] = t[1];  m[2, 3] = t[2]
    return m


def _read_accessor(gltf: dict, bin_blob: bytes, acc_idx: int) -> np.ndarray:
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    dtype = np.dtype(COMPONENT_DTYPE[acc["componentType"]])
    n_comp = TYPE_COMPONENTS[acc["type"]]
    count = int(acc["count"])
    offset = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
    stride = int(bv.get("byteStride", 0))
    elem_bytes = dtype.itemsize * n_comp

    if stride == 0 or stride == elem_bytes:
        arr = np.frombuffer(bin_blob, dtype=dtype, count=count * n_comp, offset=offset)
        arr = arr.reshape((count, n_comp)) if n_comp > 1 else arr.reshape((count,))
    else:
        out = np.empty((count, n_comp), dtype=dtype)
        for i in range(count):
            row = np.frombuffer(bin_blob, dtype=dtype, count=n_comp, offset=offset + i * stride)
            out[i] = row
        arr = out if n_comp > 1 else out.reshape((count,))

    if acc["type"] == "MAT4":
        # glTF stores MAT4 column-major -> reshape (count, 4, 4) and transpose each to row-major numpy
        arr = arr.reshape((count, 4, 4)).transpose(0, 2, 1).copy()
    return arr.copy()


class SkinnedGlbMesh:
    """Loaded glTF 2.0 rigged mesh ready for OpenGL 3.3 GPU linear-blend skinning."""

    def __init__(self, glb_path: Path):
        raw = glb_path.read_bytes()
        magic, version, total_len = struct.unpack_from("<III", raw, 0)
        assert magic == 0x46546C67 and version == 2, f"Invalid GLB: {glb_path}"

        pos = 12
        json_bytes = None
        bin_blob = b""
        while pos + 8 <= total_len:
            clen, ctype = struct.unpack_from("<II", raw, pos)
            pos += 8
            chunk = raw[pos : pos + clen]
            pos += clen
            if ctype == 0x4E4F534A:  # JSON
                json_bytes = chunk
            elif ctype == 0x004E4942:  # BIN
                bin_blob = chunk

        gltf = json.loads(json_bytes.decode("utf-8"))
        prim = gltf["meshes"][0]["primitives"][0]
        attrs = prim["attributes"]

        self.positions = _read_accessor(gltf, bin_blob, attrs["POSITION"]).astype(np.float32)
        self.normals = _read_accessor(gltf, bin_blob, attrs["NORMAL"]).astype(np.float32)
        self.uvs = _read_accessor(gltf, bin_blob, attrs["TEXCOORD_0"]).astype(np.float32)
        self.joints = _read_accessor(gltf, bin_blob, attrs["JOINTS_0"]).astype(np.float32)
        self.weights = _read_accessor(gltf, bin_blob, attrs["WEIGHTS_0"]).astype(np.float32)
        self.indices = _read_accessor(gltf, bin_blob, prim["indices"]).astype(np.uint32).reshape(-1)

        # Normalize weights defensively
        wsum = np.sum(self.weights, axis=1, keepdims=True)
        self.weights = np.where(wsum > 1e-6, self.weights / np.maximum(wsum, 1e-6), self.weights)

        # Skin hierarchy
        skin = gltf["skins"][0]
        skin_nodes = skin["joints"]
        nodes = gltf["nodes"]
        self.num_joints = len(skin_nodes)
        self.inv_bind = _read_accessor(gltf, bin_blob, skin["inverseBindMatrices"]).astype(np.float32)

        node_to_joint = {nid: ji for ji, nid in enumerate(skin_nodes)}
        self.parent_joint = [-1] * self.num_joints
        for p_nid, nd in enumerate(nodes):
            if p_nid in node_to_joint:
                for c_nid in nd.get("children", []):
                    if c_nid in node_to_joint:
                        self.parent_joint[node_to_joint[c_nid]] = node_to_joint[p_nid]

        # Topological order (parent always before child)
        self.topo_order = []
        visited = set()
        def visit(j):
            if j in visited:
                return
            p = self.parent_joint[j]
            if p >= 0:
                visit(p)
            visited.add(j)
            self.topo_order.append(j)
        for j in range(self.num_joints):
            visit(j)

        # Rest TRS & mapping from joint index -> canonical SimFrame bone index (0..11)
        canon_map = {n: i for i, n in enumerate(BONE_NAMES)}
        self.joint_names = []
        self.joint_to_canon = []
        self.rest_t = []
        self.rest_q = []
        self.rest_s = []
        self.rest_global_rot = [np.eye(3, dtype=np.float32) for _ in range(self.num_joints)]

        # Also check armature root node transform above the skeleton if any
        root_parent_m = np.eye(4, dtype=np.float32)
        for nid, nd in enumerate(nodes):
            if nid not in node_to_joint:
                for c_nid in nd.get("children", []):
                    if c_nid in node_to_joint and self.parent_joint[node_to_joint[c_nid]] == -1:
                        rt = nd.get("translation", [0.0, 0.0, 0.0])
                        rq = nd.get("rotation", [0.0, 0.0, 0.0, 1.0])
                        rs = nd.get("scale", [1.0, 1.0, 1.0])
                        root_parent_m = trs_to_mat4(rt, rq, rs)
        self.armature_root_mat = root_parent_m

        for ji, nid in enumerate(skin_nodes):
            nd = nodes[nid]
            name = nd.get("name", f"joint_{ji}")
            self.joint_names.append(name)
            self.joint_to_canon.append(canon_map.get(name, -1))
            self.rest_t.append(tuple(float(v) for v in nd.get("translation", [0.0, 0.0, 0.0])))
            self.rest_q.append(tuple(float(v) for v in nd.get("rotation", [0.0, 0.0, 0.0, 1.0])))
            self.rest_s.append(tuple(float(v) for v in nd.get("scale", [1.0, 1.0, 1.0])))

        # Precompute rest global rotations so armature-space Stage deltas convert cleanly into joint-local space
        rest_globals = [np.eye(4, dtype=np.float32) for _ in range(self.num_joints)]
        for j in self.topo_order:
            lm = trs_to_mat4(self.rest_t[j], self.rest_q[j], self.rest_s[j])
            p = self.parent_joint[j]
            rest_globals[j] = (rest_globals[p] @ lm) if p >= 0 else (self.armature_root_mat @ lm)
            # Extract orthonormal 3x3 rotation
            R = rest_globals[j][:3, :3].copy()
            for col in range(3):
                n = float(np.linalg.norm(R[:, col]))
                if n > 1e-6:
                    R[:, col] /= n
            self.rest_global_rot[j] = R

        self.pom_joint = self.joint_names.index("pom_pom") if "pom_pom" in self.joint_names else (self.num_joints - 1)
        self.last_pom_local = np.array([-0.148, 0.186, -0.044], dtype=np.float32)

        # Extract embedded glTF PBR image bytes (baseColor, metallicRoughness, normal) if present
        self.embedded_textures = {}
        mats = gltf.get("materials", [])
        textures = gltf.get("textures", [])
        images = gltf.get("images", [])
        bvs = gltf.get("bufferViews", [])

        def _extract_tex(tex_info):
            if not tex_info or "index" not in tex_info:
                return None
            ti = int(tex_info["index"])
            if ti < 0 or ti >= len(textures):
                return None
            img_idx = textures[ti].get("source")
            if img_idx is None or img_idx < 0 or img_idx >= len(images):
                return None
            bv_idx = images[img_idx].get("bufferView")
            if bv_idx is None or bv_idx < 0 or bv_idx >= len(bvs):
                return None
            bv = bvs[bv_idx]
            off = int(bv.get("byteOffset", 0))
            length = int(bv.get("byteLength", 0))
            return bin_blob[off : off + length]

        if mats:
            mat0 = mats[0]
            pbr = mat0.get("pbrMetallicRoughness", {})
            bc = _extract_tex(pbr.get("baseColorTexture"))
            mr = _extract_tex(pbr.get("metallicRoughnessTexture"))
            nm = _extract_tex(mat0.get("normalTexture"))
            if bc:
                self.embedded_textures["base"] = bc
            if mr:
                self.embedded_textures["rm"] = mr
            if nm:
                self.embedded_textures["normal"] = nm

        # Pre-interleave vertex buffer: pos(3) + normal(3) + uv(2) + joints(4) + weights(4) = 16 floats/vert
        self.interleaved = np.hstack([
            self.positions, self.normals, self.uvs, self.joints, self.weights
        ]).astype(np.float32)

    def compute_skin_matrices(self, sim_out: np.ndarray, hat_base: int, bone_header: int = 12, bone_stride: int = 7) -> np.ndarray:
        """
        Compute 12 GPU skinning matrices (column-major float32 ready for glUniformMatrix4fv(transpose=False))
        from C++17 `sim_world.h` per-bone armature-space deltas (dp, dq).
        """
        globals_m = [None] * self.num_joints
        skin_m = np.empty((self.num_joints, 4, 4), dtype=np.float32)

        for j in self.topo_order:
            canon = self.joint_to_canon[j]
            t = self.rest_t[j]
            q = self.rest_q[j]
            s = self.rest_s[j]

            if canon >= 0:
                bo = hat_base + bone_header + canon * bone_stride
                dp = np.array([sim_out[bo + 0], sim_out[bo + 1], sim_out[bo + 2]], dtype=np.float32)
                dq_m = quat_xyzw_to_mat4(sim_out[bo + 3 : bo + 7])[:3, :3]

                # Express Stage/armature-space delta in this joint's parent/local rest frame
                R_g = self.rest_global_rot[j]
                R_p = self.rest_global_rot[self.parent_joint[j]] if self.parent_joint[j] >= 0 else self.armature_root_mat[:3, :3]
                dp_parent = R_p.T @ dp
                t_new = (t[0] + float(dp_parent[0]), t[1] + float(dp_parent[1]), t[2] + float(dp_parent[2]))

                # Local delta rotation: R_local_new = R_rest_local * (R_g^T * dq_m * R_g)
                R_rest_local = quat_xyzw_to_mat4(q)[:3, :3]
                R_delta_local = R_g.T @ dq_m @ R_g
                R_new = R_rest_local @ R_delta_local

                lm = np.eye(4, dtype=np.float32)
                lm[:3, :3] = R_new * np.array(s, dtype=np.float32)[None, :]
                lm[:3, 3] = t_new
            else:
                lm = trs_to_mat4(t, q, s)

            p = self.parent_joint[j]
            globals_m[j] = (globals_m[p] @ lm) if p >= 0 else (self.armature_root_mat @ lm)
            # Column-major transpose for GLSL mat4 uniform array
            skin_m[j] = (globals_m[j] @ self.inv_bind[j]).T

        if 0 <= self.pom_joint < self.num_joints and globals_m[self.pom_joint] is not None:
            self.last_pom_local = globals_m[self.pom_joint][:3, 3].copy()
        return skin_m

    def tip_world_pos(self, model_m: np.ndarray) -> np.ndarray:
        p = np.array([self.last_pom_local[0], self.last_pom_local[1], self.last_pom_local[2], 1.0], dtype=np.float32)
        return (model_m @ p)[:3]
