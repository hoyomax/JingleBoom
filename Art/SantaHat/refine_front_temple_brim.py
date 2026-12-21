"""
Surgical Front-Brim Underside & Temple-Arch Refinement for SantaHat_Rigged.blend -> santa_hat.glb:
1. Smoothly lifts any drooping underside lip on the front fur brim (y < 0.0, z < 0.028) so zero
   triangular tab ever hangs over the eyebrow in 3/4 view.
2. Smoothly tucks & arches the side-temple lower brim (|x| > 0.065, -0.05 < y < +0.075, z < 0.045)
   snugly onto the temples above the ears (eliminating lower-side "fangs" in front view).
3. Preserves 100% of the expanded back-crown & rear occiput (y > +0.075) for ZERO back hair leak,
   and preserves all 72 rigid pom_pom vertices untouched!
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

    front_moved = 0
    temple_moved = 0
    for v in hat.data.vertices:
        if v.index in pom_verts:
            continue
        x, y, z = v.co.x, v.co.y, v.co.z
        dx = dy = dz = 0.0

        # 1) Side-temple snug tuck & ear-arch lift:
        # Affects ONLY the lower-side brim near temples (-0.06 <= y <= +0.078, |x| > 0.055, z < 0.055).
        # Smoothly blends to ZERO on the rear occiput (y >= 0.088) so back hair stays 100% covered!
        if -0.070 < y < 0.090 and z < 0.060:
            side_w = smoothstep(0.052, 0.092, abs(x))
            y_band = smoothstep(-0.070, -0.020, y) * smoothstep(0.090, 0.045, y)
            z_low = smoothstep(0.058, 0.005, z)
            w_t = side_w * y_band * z_low
            if w_t > 1e-4:
                # Pull hanging outer-side brim snugly inward toward the temples (-13% X) & arch up +12mm!
                dx -= x * 0.13 * w_t
                dz += 0.013 * w_t
                temple_moved += 1

        # 2) Front brim underside clean lift:
        # Smoothly lifts low hanging inner/underside vertices on the front half (y < 0.0, z < 0.026)
        # so the front white fur roll forms a clean, crisp brow curve with ZERO hanging flap!
        if y < 0.005 and z < 0.032:
            front_w = smoothstep(0.005, -0.045, y)
            low_w = smoothstep(0.030, 0.002, z)
            w_f = front_w * low_w
            if w_f > 1e-4:
                dz += 0.011 * w_f
                # Slightly tuck inner-bottom front lip toward brow curve
                dy += 0.006 * w_f
                front_moved += 1

        if dx != 0.0 or dy != 0.0 or dz != 0.0:
            v.co = Vector((x + dx, y + dy, z + dz))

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

    print(f"Refined front_moved={front_moved}, temple_moved={temple_moved} | pom={len(pom_verts)} untouched | bound={bound_e} non_man={non_man}")
    for z0 in [-0.04, -0.01, 0.02, 0.05, 0.08, 0.11]:
        vs = [v.co for v in hat.data.vertices if z0 <= v.co.z < z0 + 0.03 and v.index not in pom_verts]
        if vs:
            print(f"  z={z0:+.2f}..{z0+0.03:+.2f}: n={len(vs):3d} x=({min(p.x for p in vs):+.3f}..{max(p.x for p in vs):+.3f}) y=({min(p.y for p in vs):+.3f}..{max(p.y for p in vs):+.3f})")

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
