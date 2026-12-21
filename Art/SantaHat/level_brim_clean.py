"""
Clean Brim-Slope Leveling for SantaHat_Rigged.blend -> santa_hat.glb:
Eliminates the 6.1 cm Goblin front-to-back brim plunge (FRONT +0.024 -> MID_SIDE -0.018 -> BACK -0.037)
that caused drooping side/back brim arms ("temple fangs" in front view & underside tab in 3/4 view).
After leveling:
  - FRONT      : z_min ~ +0.015 (snug horizontal brow band)
  - FRONT_SIDE : z_min ~ +0.014 (clean arch over temples)
  - MID_SIDE   : z_min ~ +0.010 (zero drooping arms beside eyes!)
  - BACK       : z_min ~ -0.008 (sits cleanly just above ears while keeping full upper-back crown!)
Preserves 100% of the expanded upper-back crown wall (zero back hair leak) & all 72 rigid pom_pom verts!
"""
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(r"T:\PICO\圣诞")
BLEND_PATH = ROOT / "Art" / "SantaHat" / "SantaHat_Rigged.blend"
OUT_GLB = ROOT / "app" / "src" / "main" / "assets" / "santa_hat.glb"


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    hat = bpy.data.objects["SK_SantaHat"]
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]

    pom_vg_idx = hat.vertex_groups["pom_pom"].index
    pom_verts = {
        v.index
        for v in hat.data.vertices
        if any(g.group == pom_vg_idx and g.weight > 0.5 for g in v.groups)
    }

    # Smoothly level the lower brim ring (z < 0.095) so front, sides, and back form a natural,
    # clean wearable Santa-hat band (only ~2 cm gentle back cup instead of a 6.1 cm horseshoe plunge!)
    moved = 0
    for v in hat.data.vertices:
        if v.index in pom_verts:
            continue
        x, y, z = v.co.x, v.co.y, v.co.z
        # Fade smoothly to 0 above z = 0.115 so the upper crown folds & tail stay 100% natural!
        h_w = smoothstep(0.125, 0.015, z)
        if h_w <= 1e-4:
            continue

        # Target Z-lift as a smooth function of Y (front -> side -> back):
        #  - Front (y <= -0.04): lower gently by -0.007 m so brow brim sits snugly on hairline
        #  - Mid-side (y in [0.00..0.09]): lift +0.028 m so drooping side arms disappear completely!
        #  - Back (y >= 0.09): lift +0.027 m so rear brim sits cleanly right above ears & covers occiput!
        front_drop = -0.007 * smoothstep(0.01, -0.06, y)
        side_back_lift = 0.028 * smoothstep(-0.015, 0.055, y)
        # Keep a tiny extra -0.004 m natural cup right at the center-back occiput (y > 0.13)
        center_back_cup = -0.004 * smoothstep(0.11, 0.17, y) * smoothstep(0.075, 0.025, abs(x))

        dz = (front_drop + side_back_lift + center_back_cup) * h_w

        # Also gently tuck any remaining outer-side brim bulge at the mid-side temples (|x| > 0.072, y in [-0.02..0.11], z < 0.05)
        side_tuck = smoothstep(0.068, 0.098, abs(x)) * smoothstep(-0.03, 0.01, y) * smoothstep(0.13, 0.07, y) * smoothstep(0.055, 0.005, z)
        dx = -x * 0.08 * side_tuck

        v.co = Vector((x + dx, y, z + dz))
        moved += 1

    hat.data.update()

    bm = bmesh.new()
    bm.from_mesh(hat.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bound_e = sum(1 for e in bm.edges if e.is_boundary)
    non_man = sum(1 for e in bm.edges if not e.is_manifold)
    bm.to_mesh(hat.data)
    bm.free()
    for poly in hat.data.polygons:
        poly.use_smooth = True

    # Sync brim_back / brim_left / brim_right bone Z gently so rig flex stays aligned
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for bname, bdz in (("brim_back", 0.020), ("brim_left", 0.016), ("brim_right", 0.016), ("brim_front", -0.005)):
        eb = arm.data.edit_bones.get(bname)
        if eb is not None:
            eb.head.z += bdz
            eb.tail.z += bdz
    bpy.ops.object.mode_set(mode="OBJECT")

    print(f"Leveled {moved} brim/lower-crown verts | pom={len(pom_verts)} untouched | bound={bound_e} non_man={non_man}")
    for name, fn in [
        ("FRONT", lambda p: p.y < -0.06),
        ("FRONT_SIDE", lambda p: -0.06 <= p.y < 0.02 and abs(p.x) > 0.06),
        ("MID_SIDE", lambda p: 0.02 <= p.y < 0.09 and abs(p.x) > 0.06),
        ("BACK", lambda p: p.y >= 0.09),
    ]:
        vs = [v for v in hat.data.vertices if fn(v.co) and v.co.z < 0.08]
        if vs:
            print(f"  {name:10s}: z_min={min(v.co.z for v in vs):+.3f} z_max={max(v.co.z for v in vs):+.3f} x=({min(v.co.x for v in vs):+.3f}..{max(v.co.x for v in vs):+.3f})")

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
    print(f"Re-exported {OUT_GLB} ({OUT_GLB.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
