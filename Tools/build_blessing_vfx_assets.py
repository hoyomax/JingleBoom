"""
Unified Blessing VFX Asset Builder for BOTH PICO Space Pro (`app/src/main/assets/blessings/`)
and PC Live MR Player (`Tools/LiveMRPlayer/blessing_particles.npz`):
  - Processes all 9 locked MJ V9 3K (2944x1648) particle calligraphy artworks:
      0 圣诞快乐 | 1 福星高照 | 2 奇遇不断 | 3 虎虎生威 | 4 马到成功
      5 锦鲤附体 | 6 心想事成 | 7 事事如意 | 8 财源广进
  - Extracts true daylight-contrast transparent RGBA textures (`1024x512`) with organic velvety
    tinted stroke-contour cushion so bright gold/fire/emerald calligraphy pops over BOTH bright
    daylight sky and dark backgrounds (ZERO rectangular box!).
  - Exports `app/src/main/assets/blessings/blessing_00.png .. blessing_08.png`.
  - Exports `app/src/main/assets/blessings/blessing_particles.bin` (XMBP binary format: 6-color MJ
    palettes + 240 stroke/contour/crest anchors per style for PICO Space Pro `BlessingTextVfx.kt`).
  - Exports `Tools/LiveMRPlayer/blessing_particles.npz` (`9 x 1600 x 7` float32 static-VBO GPU
    stroke particles for Disney comet-arc particle assembly & wind dissolve!).
"""

import struct
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(r"T:\PICO\圣诞")
MJ_DIR = ROOT / "output" / "blessing_vfx_mj"
OUT_BLESSINGS = ROOT / "app" / "src" / "main" / "assets" / "blessings"
OUT_PARTICLES_BIN = OUT_BLESSINGS / "blessing_particles.bin"
OUT_PARTICLES_NPZ = ROOT / "Tools" / "LiveMRPlayer" / "blessing_particles.npz"

TARGET_W, TARGET_H = 1024, 512
GPU_PARTICLES_PER_STYLE = 1600
PICO_ANCHORS_PER_STYLE = 240

# Exact index order matching SimFrame.STYLE_SANTA (0) .. SimFrame.STYLE_CAISHEN (8)!
# Each entry carries its authentic 6-color MJ palette (for PICO Space Pro 3D particle materials & PC shader accents).
STYLE_SPECS = [
    (0, "01_shengdan.png", "圣诞快乐", [
        (1.00, 0.28, 0.22), (1.00, 0.86, 0.36), (0.30, 0.92, 0.56),
        (1.00, 0.98, 0.92), (1.00, 0.54, 0.30), (0.62, 0.94, 1.00),
    ]),
    (1, "02_fuxing.png", "福星高照", [
        (1.00, 0.34, 0.14), (1.00, 0.78, 0.28), (0.28, 0.86, 0.68),
        (1.00, 0.96, 0.84), (0.96, 0.22, 0.12), (0.48, 0.92, 0.78),
    ]),
    (2, "03_qiyu.png", "奇遇不断", [
        (0.36, 1.00, 0.62), (1.00, 0.84, 0.34), (0.22, 0.92, 0.80),
        (0.92, 1.00, 0.94), (0.62, 1.00, 0.44), (1.00, 0.66, 0.26),
    ]),
    (3, "04_huhu.png", "虎虎生威", [
        (1.00, 0.46, 0.10), (1.00, 0.84, 0.26), (1.00, 0.22, 0.10),
        (1.00, 0.97, 0.86), (1.00, 0.64, 0.16), (0.96, 0.34, 0.08),
    ]),
    (4, "05_madao.png", "马到成功", [
        (1.00, 0.74, 0.18), (0.18, 0.94, 0.88), (1.00, 0.92, 0.52),
        (1.00, 0.98, 0.92), (0.94, 0.52, 0.14), (0.38, 0.98, 0.96),
    ]),
    (5, "06_jinli.png", "锦鲤附体", [
        (1.00, 0.34, 0.18), (1.00, 0.82, 0.34), (0.52, 0.78, 1.00),
        (1.00, 0.96, 0.90), (0.96, 0.24, 0.26), (0.76, 0.58, 1.00),
    ]),
    (6, "07_xinxiang.png", "心想事成", [
        (1.00, 0.84, 0.42), (1.00, 0.96, 0.76), (0.94, 0.64, 0.22),
        (1.00, 0.99, 0.94), (0.98, 0.76, 0.32), (0.86, 0.62, 0.28),
    ]),
    (7, "08_shishi.png", "事事如意", [
        (1.00, 0.54, 0.12), (1.00, 0.86, 0.30), (0.28, 0.92, 0.48),
        (1.00, 0.97, 0.86), (0.96, 0.38, 0.10), (0.48, 0.96, 0.58),
    ]),
    (8, "09_caiyuan.png", "财源广进", [
        (1.00, 0.76, 0.18), (1.00, 0.94, 0.52), (0.92, 0.52, 0.08),
        (1.00, 0.98, 0.90), (1.00, 0.84, 0.28), (0.88, 0.62, 0.14),
    ]),
]


def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / max(e1 - e0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def nearest_palette_idx(rgb: tuple[float, float, float], pal: list[tuple[float, float, float]]) -> int:
    best_i = 0
    best_d = 1e9
    r, g, b = rgb
    for idx, (pr, pg, pb) in enumerate(pal):
        d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
        if d < best_d:
            best_d = d
            best_i = idx
    return best_i


def process_one(style_id: int, src_name: str, phrase: str, pal: list[tuple[float, float, float]]):
    src = MJ_DIR / src_name
    arr = np.asarray(Image.open(src).convert("RGB"), dtype=np.float32) / 255.0
    h, w, _ = arr.shape

    cmax = arr.max(axis=2)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    energy = np.maximum(cmax, lum * 1.15)

    # Tight auto-crop with clean 2:1 aspect ratio so 4 characters fill the spatial banner crisply
    ys, xs = np.where(energy > 0.11)
    if len(xs) > 50:
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())
        pad_x = int((x1 - x0) * 0.055)
        pad_y = int((y1 - y0) * 0.090)
        x0 = max(0, x0 - pad_x); x1 = min(w, x1 + pad_x)
        y0 = max(0, y0 - pad_y); y1 = min(h, y1 + pad_y)
        bw, bh = x1 - x0, y1 - y0
        if bw / max(bh, 1) > 2.0:
            need_h = int(bw / 2.0)
            cy = (y0 + y1) // 2
            y0 = max(0, cy - need_h // 2)
            y1 = min(h, y0 + need_h)
        else:
            need_w = int(bh * 2.0)
            cx = (x0 + x1) // 2
            x0 = max(0, cx - need_w // 2)
            x1 = min(w, x0 + need_w)
        arr = arr[y0:y1, x0:x1, :]

    pil_crop = Image.fromarray((np.clip(arr, 0, 1) * 255.0).astype(np.uint8)).resize(
        (TARGET_W, TARGET_H), Image.Resampling.LANCZOS
    )
    rgb = np.asarray(pil_crop, dtype=np.float32) / 255.0
    cmax = rgb.max(axis=2)

    alpha_soft = smoothstep(0.060, 0.42, cmax)
    alpha_core = smoothstep(0.16, 0.52, cmax)
    alpha_raw = np.clip(alpha_soft * 0.65 + alpha_core * 0.60, 0.0, 1.0)

    fx = np.minimum(np.linspace(0, 1, TARGET_W), np.linspace(1, 0, TARGET_W))
    fy = np.minimum(np.linspace(0, 1, TARGET_H), np.linspace(1, 0, TARGET_H))
    edge_mask = smoothstep(0.0, 0.025, fx)[None, :] * smoothstep(0.0, 0.04, fy)[:, None]
    alpha_raw = alpha_raw * edge_mask

    # Soft tinted contour contrast cushion hugging ONLY the calligraphy strokes -> pops over bright daytime skies!
    a_img = Image.fromarray((alpha_raw * 255.0).astype(np.uint8), mode="L")
    a_blur = np.asarray(a_img.filter(ImageFilter.GaussianBlur(radius=9.0)), dtype=np.float32) / 255.0
    shadow_halo = np.clip(a_blur * 0.72, 0.0, 0.68) * edge_mask
    alpha = np.clip(np.maximum(alpha_raw, shadow_halo), 0.0, 1.0)

    rgb_sat = np.power(np.clip(rgb, 0.0, 1.0), 0.88)
    stroke_mix = np.clip(alpha_raw / np.maximum(alpha, 1e-4), 0.0, 1.0)[:, :, None]
    tint = np.array(pal[0], dtype=np.float32)[None, None, :] * 0.10
    rgb_out = tint * (1.0 - stroke_mix) + rgb_sat * stroke_mix
    rgb_out[alpha < 0.004] = 0.0

    rgba_u8 = np.zeros((TARGET_H, TARGET_W, 4), dtype=np.uint8)
    rgba_u8[:, :, :3] = np.clip(rgb_out * 255.0, 0, 255).astype(np.uint8)
    rgba_u8[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)

    out_png = OUT_BLESSINGS / f"blessing_0{style_id}.png"
    Image.fromarray(rgba_u8, mode="RGBA").save(out_png, format="PNG", optimize=True, compress_level=9)

    # Sample 1,600 importance-weighted GPU stroke particles (72% core strokes + 28% outer particle wisps!)
    rng = np.random.default_rng(2026 + style_id * 113)
    core_y, core_x = np.where((cmax > 0.36) & (alpha_raw > 0.42))
    wisp_y, wisp_x = np.where((cmax > 0.14) & (cmax <= 0.42) & (alpha_raw > 0.12))

    n_core = int(GPU_PARTICLES_PER_STYLE * 0.72)
    n_wisp = GPU_PARTICLES_PER_STYLE - n_core
    p_arr = np.zeros((GPU_PARTICLES_PER_STYLE, 7), dtype=np.float32)  # [u, v, r, g, b, sz_w, is_wisp]

    def fill_samples(ys_arr, xs_arr, count, start_i, wisp_flag):
        if len(xs_arr) == 0:
            return
        w_prob = np.power(np.clip(cmax[ys_arr, xs_arr], 0.05, 1.0), 1.35)
        w_prob /= w_prob.sum()
        picks = rng.choice(len(xs_arr), size=count, replace=(len(xs_arr) < count), p=w_prob)
        for k, ii in enumerate(picks):
            px, py = int(xs_arr[ii]), int(ys_arr[ii])
            u = px / float(TARGET_W - 1)
            v = py / float(TARGET_H - 1)
            cr, cg, cb = rgb_sat[py, px]
            cm = max(float(cr), float(cg), float(cb), 1e-4)
            boost = 1.0 / max(cm, 0.42)
            cr = min(1.0, float(cr) * boost)
            cg = min(1.0, float(cg) * boost)
            cb = min(1.0, float(cb) * boost)
            sz_w = float(rng.uniform(0.55, 1.35) * (0.75 + 0.55 * float(cmax[py, px])))
            p_arr[start_i + k] = (u, v, cr, cg, cb, sz_w, wisp_flag)

    fill_samples(core_y, core_x, n_core, 0, 0.0)
    fill_samples(wisp_y if len(wisp_x) > 30 else core_y, wisp_x if len(wisp_x) > 30 else core_x, n_wisp, n_core, 1.0)
    p_arr = p_arr[np.argsort(p_arr[:, 0])]

    # Build 240 PICO Space Pro XMBP anchors (centered u in [-0.5..+0.5], v in [-0.5..+0.5] Y-up!)
    pico_anchors = []
    stride = max(1, GPU_PARTICLES_PER_STYLE // PICO_ANCHORS_PER_STYLE)
    for k in range(PICO_ANCHORS_PER_STYLE):
        row = p_arr[min(GPU_PARTICLES_PER_STYLE - 1, k * stride)]
        u_c = float(row[0]) - 0.5
        v_c = 0.5 - float(row[1])
        cr, cg, cb = float(row[2]), float(row[3]), float(row[4])
        sz_w = float(row[5])
        is_wisp = row[6] > 0.5
        # Flag: 1 = hero bright highlight star crest, 2 = wispy contour sparkle, 0 = stroke body
        flg = 2 if is_wisp else (1 if sz_w > 1.35 else 0)
        dly = float(row[0]) * 0.36
        pidx = nearest_palette_idx((cr, cg, cb), pal)
        pico_anchors.append((u_c, v_c, cr, cg, cb, sz_w, dly, flg, pidx))

    print(f"OK blessing_0{style_id}.png ({phrase}) | {out_png.stat().st_size/1024:6.1f} KB | gpu={len(p_arr)} pico={len(pico_anchors)}")
    return p_arr, pico_anchors


def main():
    OUT_BLESSINGS.mkdir(parents=True, exist_ok=True)
    all_gpu = np.zeros((9, GPU_PARTICLES_PER_STYLE, 7), dtype=np.float32)

    # Pack XMBP binary for PICO Space Pro `BlessingTextVfx.kt`
    bin_buf = bytearray()
    bin_buf.extend(struct.pack(">4sHHHH", b"XMBP", 1, 9, PICO_ANCHORS_PER_STYLE, 6))

    for st_id, fn, phrase, pal in STYLE_SPECS:
        p_arr, pico_anchors = process_one(st_id, fn, phrase, pal)
        all_gpu[st_id] = p_arr
        for r, g, b in pal:
            bin_buf.extend(struct.pack(">fff", float(r), float(g), float(b)))
        for u_c, v_c, cr, cg, cb, sz_w, dly, flg, pidx in pico_anchors:
            bin_buf.extend(struct.pack(
                ">ffBBBBBBBB",
                u_c, v_c,
                int(max(0, min(255, round(cr * 255)))),
                int(max(0, min(255, round(cg * 255)))),
                int(max(0, min(255, round(cb * 255)))),
                int(max(0, min(255, round((sz_w / 2.0) * 255)))),
                int(max(0, min(255, round((dly / 0.36) * 255)))),
                int(flg),
                int(pidx),
                0,
            ))

    OUT_PARTICLES_BIN.write_bytes(bytes(bin_buf))
    np.savez_compressed(OUT_PARTICLES_NPZ, particles=all_gpu)
    print(f"PACKED XMBP -> {OUT_PARTICLES_BIN} ({len(bin_buf)/1024:.1f} KB) | NPZ -> {OUT_PARTICLES_NPZ} ({OUT_PARTICLES_NPZ.stat().st_size/1024:.1f} KB)")


if __name__ == "__main__":
    main()
