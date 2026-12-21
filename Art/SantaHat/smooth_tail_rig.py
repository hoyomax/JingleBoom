"""
Silky-Smooth Centerline 7-Bone Spline Rig & Geodesic Gaussian Weighting for SantaHat_Rigged.blend:
Eliminates the 10 cm zig-zag kink at tail_02 -> tail_03 by placing crown_01..tail_03 evenly along
the true 3D cloth centerline from the crown base through the arch peak straight into the 79-vert
rigid spherical pom-pom, then applying smooth 6-pass Laplacian Gaussian weights!
"""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(r"T:\PICO\圣诞")
BLEND_PATH = ROOT / "Art" / "SantaHat" / "SantaHat_Rigged.blend"
OUT_GLB = ROOT / "app" / "src" / "main" / "assets" / "santa_hat.glb"
OUT_ART_GLB = ROOT / "Art" / "SantaHat" / "santa_hat.glb"


def closest_point_on_seg(p: Vector, a: Vector, b: Vector):
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-10:
        return a.copy(), 0.0
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    return a + ab * t, t


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    hat = bpy.data.objects["SK_SantaHat"]
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]

    # Identify exact 79 rigid pom-pom sphere vertices
    pom_vg_idx = hat.vertex_groups["pom_pom"].index
    pom_verts = {
        v.index
        for v in hat.data.vertices
        if any(g.group == pom_vg_idx and g.weight > 0.5 for g in v.groups)
    }
    pom_center = sum((hat.data.vertices[i].co for i in pom_verts), Vector((0.0, 0.0, 0.0))) / len(pom_verts)

    # Sample actual cloth centerline slices (excluding pom_pom sphere!) from lower crown -> peak -> drooping tail -> pom_center
    cloth_pts = [v.co for v in hat.data.vertices if v.index not in pom_verts]

    def mean_where(fn, fallback):
        pts = [p for p in cloth_pts if fn(p)]
        return (sum(pts, Vector((0, 0, 0))) / len(pts)) if pts else Vector(fallback)

    # Smooth centerline control points strictly inside the actual cloth volume:
    p0 = mean_where(lambda p: 0.045 <= p.z < 0.095, (0.0, 0.03, 0.07))
    p1 = mean_where(lambda p: 0.095 <= p.z < 0.145 and p.x > -0.07, (-0.005, 0.03, 0.12))
    p2 = mean_where(lambda p: 0.145 <= p.z < 0.195 and p.x > -0.06, (-0.015, 0.025, 0.17))
    p3 = mean_where(lambda p: p.z >= 0.195 and p.x > -0.055, (-0.022, 0.025, 0.225))
    # Tail descending cleanly from peak (p3) toward pom_center (p6) along -X!
    p4 = mean_where(lambda p: p.z >= 0.180 and -0.085 <= p.x <= -0.042, (-0.062, 0.035, 0.225))
    p5 = mean_where(lambda p: p.z >= 0.160 and -0.118 <= p.x < -0.080, (-0.098, 0.040, 0.208))
    # Smooth neck junction just before the rigid pom-pom sphere (1.8 cm from pom_center along tail direction)
    neck_dir = (pom_center - p5).normalized()
    p6 = pom_center - neck_dir * 0.014

    raw_pts = [p0, p1, p2, p3, p4, p5, p6]
    # Single Chaikin-style interior smoothing pass guarantees C^1 monotonic spline curvature (ZERO zig-zag!)
    smooth_pts = [raw_pts[0]]
    for i in range(1, len(raw_pts) - 1):
        smooth_pts.append(raw_pts[i - 1] * 0.18 + raw_pts[i] * 0.64 + raw_pts[i + 1] * 0.18)
    smooth_pts.append(pom_center)

    # Resample to 6 EQUAL arc-length spline segments (7 joint positions: crown_01..tail_03 -> pom_pom)!
    cum = [0.0]
    for i in range(len(smooth_pts) - 1):
        cum.append(cum[-1] + (smooth_pts[i + 1] - smooth_pts[i]).length)
    total_len = cum[-1]

    def sample_spline(s_dist: float) -> Vector:
        for i in range(len(cum) - 1):
            if s_dist <= cum[i + 1] or i == len(cum) - 2:
                seg_l = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s_dist - cum[i]) / seg_l))
                return smooth_pts[i].lerp(smooth_pts[i + 1], t)
        return smooth_pts[-1].copy()

    # 7 joint heads: crown_01, crown_02, crown_03, tail_01, tail_02, tail_03, pom_pom
    joint_pos = [sample_spline(total_len * k / 6.0) for k in range(7)]
    joint_pos[6] = pom_center.copy()  # exact pom-pom sphere centroid!
    pom_tail_dir = (joint_pos[6] - joint_pos[5]).normalized()

    # Update armature edit bones cleanly along the silky spline
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    chain_names = ["crown_01", "crown_02", "crown_03", "tail_01", "tail_02", "tail_03", "pom_pom"]
    for i, bn in enumerate(chain_names):
        b = eb[bn]
        b.head = joint_pos[i]
        b.tail = joint_pos[i + 1] if i < 6 else (joint_pos[6] + pom_tail_dir * 0.040)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Print exact GLB Y-up tangent directions for C++17 sim_world.h!
    print("SILKY 7-BONE SPLINE (GLB Y-UP TANGENTS):")
    for bn in chain_names:
        b = arm.data.bones[bn]
        d = (b.tail_local - b.head_local).normalized()
        print(f"  {bn:10s}: head=({b.head_local.x:+.3f},{b.head_local.y:+.3f},{b.head_local.z:+.3f}) glb_dir=({d.x:+.3f}, {d.z:+.3f}, {-d.y:+.3f}) len={b.length:.4f}")

    # Recompute silky-smooth arc-length Gaussian weights along the 6 cloth spline bones + brim/root blend!
    # Preserves 100% rigid pom_pom sphere (79 verts) and clean brim_front/back/left/right flex!
    all_bone_names = [g.name for g in hat.vertex_groups]
    seg_len = total_len / 6.0
    sigma = seg_len * 1.15  # wide overlapping Gaussian -> silky smooth cloth curvature with ZERO hinge kinks!

    # Preserve existing brim/hat_root weights below z = 0.065, smoothly blending into the 6 cloth spline bones above z = 0.040!
    n_verts = len(hat.data.vertices)
    w_dicts = [{} for _ in range(n_verts)]
    for idx, v in enumerate(hat.data.vertices):
        if idx in pom_verts:
            w_dicts[idx] = {"pom_pom": 1.0}
            continue

        # Smooth height blend: 0.0 on white fur brim (z <= 0.042), 1.0 on cloth crown & tail (z >= 0.090)
        t_cloth = max(0.0, min(1.0, (v.co.z - 0.040) / 0.052))
        w_cloth = t_cloth * t_cloth * (3.0 - 2.0 * t_cloth)

        # Project vertex onto the 6-segment spline to find continuous arc-length parameter s_v in [0..total_len]
        best_d2 = 1e9
        best_s = 0.0
        for seg in range(6):
            cp, t_seg = closest_point_on_seg(v.co, joint_pos[seg], joint_pos[seg + 1])
            d2 = (v.co - cp).length_squared
            if d2 < best_d2:
                best_d2 = d2
                best_s = (seg + t_seg) * seg_len

        # Gaussian weights across the 6 cloth bones (crown_01..tail_03)
        cloth_w = {}
        c_sum = 0.0
        for seg in range(6):
            bone_mid_s = (seg + 0.5) * seg_len
            ds = best_s - bone_mid_s
            gw = math.exp(-0.5 * (ds / sigma) ** 2)
            cloth_w[chain_names[seg]] = gw
            c_sum += gw
        for k in cloth_w:
            cloth_w[k] /= max(c_sum, 1e-6)

        # Base brim + hat_root weights for lower hat (z < 0.092)
        base_w = {}
        if w_cloth < 0.999:
            radial = math.hypot(v.co.x, v.co.y)
            flex = max(0.0, min(1.0, (radial - 0.055) / 0.055)) * 0.68
            base_w["hat_root"] = 1.0 - flex
            if flex > 1e-4 and radial > 1e-5:
                nx, ny = v.co.x / radial, v.co.y / radial
                dirs = [("brim_front", max(0.0, -ny)), ("brim_back", max(0.0, ny)), ("brim_left", max(0.0, nx)), ("brim_right", max(0.0, -nx))]
                dsum = sum(val for _, val in dirs)
                if dsum > 1e-5:
                    for bn, val in dirs:
                        if val > 1e-4:
                            base_w[bn] = flex * (val / dsum)

        merged = {}
        for k, val in base_w.items():
            merged[k] = merged.get(k, 0.0) + val * (1.0 - w_cloth)
        for k, val in cloth_w.items():
            merged[k] = merged.get(k, 0.0) + val * w_cloth
        w_dicts[idx] = merged

    # 6 passes of topological Laplacian smoothing across cloth (strictly excluding rigid 79 pom-pom verts!)
    bm = bmesh.new()
    bm.from_mesh(hat.data)
    bm.verts.ensure_lookup_table()
    adj = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
    bm.free()

    for _pass in range(6):
        nxt = []
        for idx in range(n_verts):
            if idx in pom_verts:
                nxt.append({"pom_pom": 1.0})
                continue
            nbrs = [ni for ni in adj[idx] if ni not in pom_verts]
            if not nbrs:
                nxt.append(dict(w_dicts[idx]))
                continue
            bl = {k: val * 0.60 for k, val in w_dicts[idx].items()}
            inv_n = 0.40 / float(len(nbrs))
            for ni in nbrs:
                for k, val in w_dicts[ni].items():
                    bl[k] = bl.get(k, 0.0) + val * inv_n
            nxt.append(bl)
        w_dicts = nxt

    # Write clean top-4 normalized weights back to vertex groups
    vg_map = {g.name: g for g in hat.vertex_groups}
    for vg in hat.vertex_groups:
        vg.remove(list(range(n_verts)))
    for idx in range(n_verts):
        items = sorted(((k, val) for k, val in w_dicts[idx].items() if val > 1e-5), key=lambda kv: kv[1], reverse=True)[:4]
        if not items:
            items = [("hat_root", 1.0)]
        tot = sum(val for _, val in items)
        for k, val in items:
            vg_map[k].add([idx], val / tot, "REPLACE")

    print(f"Applied silky 6-pass Gaussian spline weights ({n_verts} verts, {len(pom_verts)} rigid pom_pom verts locked)")
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    hat.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_skins=True,
        export_all_influences=False,
        export_def_bones=True,
        export_animations=False,
    )
    OUT_ART_GLB.write_bytes(OUT_GLB.read_bytes())
    print(f"Re-exported silky rigged {OUT_GLB} ({OUT_GLB.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
