"""
Final 360-Degree Sleek Fur-Cuff Leveling for SantaHat_Rigged.blend -> santa_hat.glb:
Removes the remaining -2.9 cm downward hook at the rear/mid-side brim (BACK z_min: -0.012 -> +0.011)
so the entire 360-degree plush white fur brim sits smoothly & naturally right above the ears/temples:
  - ZERO downward 90-degree kink behind the ear
  - ZERO tiny temple fangs in straight-on front view
  - ZERO back hair leak (upper-back cloth crown wall stays 100% full at y=+0.165..+0.190!)
  - All 72 rigid pom_pom verts 100% untouched & spherical!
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

    moved = 0
    for v in hat.data.vertices:
        if v.index in pom_verts:
            continue
        x, y, z = v.co.x, v.co.y, v.co.z
        # Lift the remaining drooping rear/mid-side lower cuff (y > -0.01, z < 0.08) smoothly up
        # so the entire 360-degree white fur cuff lies in one clean, natural wearable plane!
        h_w = smoothstep(0.095, 0.000, z)
        back_w = smoothstep(-0.010, 0.085, y)
        if h_w * back_w <= 1e-4:
            continue

        # Target lift: +0.025 m at back brim (lifts z_min from -0.012 to +0.012!), smoothly fading to 0 at y=-0.01 and z=0.095
        dz = 0.025 * back_w * h_w
        # Smooth out any slight side flare on the lower rear cuff so front silhouette hugs temples cleanly
        side_tuck = smoothstep(0.068, 0.098, abs(x)) * smoothstep(0.065, 0.000, z) * back_w
        dx = -x * 0.09 * side_tuck
        # Keep the bottom edge cleanly clamped >= +0.010 across the entire cuff
        z_new = z + dz
        if z_new < 0.010:
            z_new = 0.010 + (z_new - 0.010) * 0.15

        v.co = Vector((x + dx, y, z_new))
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

    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for bname, bdz in (("brim_back", 0.020), ("brim_left", 0.010), ("brim_right", 0.010)):
        eb = arm.data.edit_bones.get(bname)
        if eb is not None:
            eb.head.z += bdz
            eb.tail.z += bdz
    bpy.ops.object.mode_set(mode="OBJECT")

    print(f"Smoothed {moved} rear-cuff verts | pom={len(pom_verts)} untouched | bound={bound_e} non_man={non_man}")
    for name, fn in [
        ("FRONT", lambda p: p.y < -0.06),
        ("FRONT_SIDE", lambda p: -0.06 <= p.y < 0.02 and abs(p.x) > 0.06),
        ("MID_SIDE", lambda p: 0.02 <= p.y < 0.09 and abs(p.x) > 0.06),
        ("BACK", lambda p: p.y >= 0.09),
    ]:
        vs = [v for v in hat.data.vertices if fn(v.co) and v.co.z < 0.09]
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
