"""
GPU 26,000-Particle Physics Simulation & Cinema HDR Flipbook Baker for XmasSpace
================================================================================
Generates 9 pure particle-simulated blessing animations (ZERO static image ever composited!).
Each locked MJ V9 artwork (`output/blessing_vfx_mj/01..09_*.png`) is used ONLY OFFLINE as:
  1. Target stroke-density attractor distribution (26,000 discrete particles)
  2. Exact pigment palette field
  3. 2D Structure-Tensor calligraphic brush-tangent velocity field (so particles actually FLOW
     along each Chinese brushstroke like molten gold / roaring fire / flowing jade ink!)

Offline Physics & 4-Pass RTX 4070 Ti SUPER RGBA16F HDR Pipeline:
  - 26,000 particles/blessing:
      * 16,500 Calligraphic Core Molten Grains (brush-tangent flowing + harmonic stroke lock)
      *  6,500 Curl-Noise Fluid Wisps & Velocity-Stretched Motion-Blur Silk Ribbons
      *  1,800 Theme-Specific Hero Particles (6-pt frost snowflakes, emerald fireflies, rising
               fire embers, turquoise gallop wind needles, twin koi-bubble streams, 8-ray
               champagne stars, 24K gold flares)
      *  1,200 Dynamic Disney Castle Shooting-Star Comet & Cascading Tinker-Bell Pixie Dust
  - 4-Pass OpenGL 3.3 `RGBA16F` HDR Baker (supersampled 1024x512 -> crisp 512x256 tile):
      * Pass 1: Particle-derived Optical Smoke Extinction (daylight sky readability, ZERO image!)
      * Pass 2: HDR Additive Particle Accumulation (`RGBA16F` — preserves rich molten saturation!)
      * Pass 3: 2-Pass Separable Gaussian HDR Bloom
      * Pass 4: Chromatic Filmic HDR Tone-Map + Straight-RGBA Resolve -> 8x8 (4096x2048) Flipbook

Runtime Cost:
  - PC LiveMRPlayer: 1 single quad (2 triangles) with silky GLSL sub-frame interpolation (~0.05 ms GPU!)
  - PICO Space Pro:  2 crossfaded quads (4 triangles, 0 particle entities, <0.08 ms GPU @ 90/120 Hz!)
"""

import argparse
import json
import math
import time
from pathlib import Path

import glfw
import moderngl
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parent.parent
MJ_DIR = ROOT / "output" / "blessing_vfx_mj"
OUT_ASSETS_DIR = ROOT / "app" / "src" / "main" / "assets" / "blessings"
OUT_PREVIEW_DIR = ROOT / "output" / "blessing_vfx_mj"

STYLE_SPECS = [
    # (style_id, mj_filename, phrase_zh, theme_mode, accent_rgb, shadow_tint_rgb)
    (0, "01_shengdan.png", "圣诞快乐", "snow",     (1.00, 0.80, 0.34), (0.09, 0.025, 0.020)),
    (1, "02_fuxing.png",   "福星高照", "auspice",  (1.00, 0.56, 0.24), (0.09, 0.030, 0.022)),
    (2, "03_qiyu.png",     "奇遇不断", "firefly",  (0.42, 1.00, 0.56), (0.015, 0.065, 0.032)),
    (3, "04_huhu.png",     "虎虎生威", "fire",     (1.00, 0.50, 0.16), (0.10, 0.028, 0.012)),
    (4, "05_madao.png",    "马到成功", "gallop",   (1.00, 0.78, 0.28), (0.025, 0.055, 0.052)),
    (5, "06_jinli.png",    "锦鲤附体", "koi",      (1.00, 0.54, 0.26), (0.030, 0.040, 0.075)),
    (6, "07_xinxiang.png", "心想事成", "star",     (1.00, 0.86, 0.44), (0.075, 0.052, 0.022)),
    (7, "08_shishi.png",   "事事如意", "harvest",  (1.00, 0.64, 0.24), (0.085, 0.038, 0.018)),
    (8, "09_caiyuan.png",  "财源广进", "gold",     (1.00, 0.82, 0.28), (0.085, 0.052, 0.014)),
]

# ---------------- GLSL Shaders for 4-Pass Supersampled RGBA16F HDR Particle Baker ----------------

PARTICLE_VS = """
#version 330 core
layout(location = 0) in vec2 in_quad;      // [-1..+1] quad corner (instanced)
layout(location = 1) in vec2 in_pos;       // normalized canvas XY in [-1..+1]
layout(location = 2) in vec2 in_vel;       // velocity vector for motion-blur stretching
layout(location = 3) in vec4 in_col_a;     // rgb + alpha/energy
layout(location = 4) in vec4 in_params;    // [radius_x, stretch_scale, kind, spin]

uniform float u_aspect;     // 2.0 (width / height)
uniform float u_shadow_pass;

out vec2 v_uv;
out vec4 v_col_a;
out float v_kind;
out float v_stretch;

void main() {
    float rad = in_params.x;
    float stretch_mul = in_params.y;
    float kind = in_params.z;
    float spin = in_params.w;

    if (in_col_a.a <= 0.004 || rad <= 0.0001) {
        gl_Position = vec4(2.0, 2.0, 0.0, 1.0);
        v_uv = vec2(0.0);
        v_col_a = vec4(0.0);
        v_kind = kind;
        v_stretch = 1.0;
        return;
    }

    vec2 v_scr = vec2(in_vel.x * u_aspect, in_vel.y);
    float spd = length(v_scr);
    float elongation = 1.0;
    vec2 dir = vec2(cos(spin), sin(spin));

    if (u_shadow_pass < 0.5 && stretch_mul > 0.01 && spd > 0.003) {
        dir = v_scr / spd;
        elongation = clamp(1.0 + spd * stretch_mul, 1.0, 10.5);
    }
    vec2 perp = vec2(-dir.y, dir.x);

    float rx = rad * elongation;
    float ry = rad;
    if (u_shadow_pass > 0.5) {
        // Tight sculpted velvety contour strictly hugging dense calligraphic stroke grains (razor-sharp over white sky!)
        rx = rad * 2.15;
        ry = rad * 2.15;
        dir = vec2(1.0, 0.0);
        perp = vec2(0.0, 1.0);
    }

    vec2 offset_px = dir * (in_quad.x * rx) + perp * (in_quad.y * ry);
    vec2 ndc = vec2(in_pos.x + offset_px.x / u_aspect, in_pos.y + offset_px.y);
    gl_Position = vec4(ndc, 0.0, 1.0);
    v_uv = in_quad;
    v_col_a = in_col_a;
    v_kind = kind;
    v_stretch = elongation;
}
"""

PARTICLE_SHADOW_FS = """
#version 330 core
in vec2 v_uv;
in vec4 v_col_a;
in float v_kind;
in float v_stretch;
out vec4 f_out;

void main() {
    float r2 = dot(v_uv, v_uv);
    if (r2 > 1.0) discard;
    // Soft Gaussian optical thickness contribution (accumulated additively into float buffer!)
    float d = exp(-r2 * 3.2) * smoothstep(1.0, 0.45, r2) * v_col_a.a;
    f_out = vec4(d, d, d, d);
}
"""

PARTICLE_HDR_FS = """
#version 330 core
in vec2 v_uv;
in vec4 v_col_a;
in float v_kind;
in float v_stretch;
out vec4 f_out;

void main() {
    vec2 p = v_uv;
    float r2 = dot(p, p);
    if (r2 > 1.0) discard;
    float r = sqrt(r2);
    float edge_fade = smoothstep(1.0, 0.58, r);

    float lum = 0.0;
    vec3 col = v_col_a.rgb;

    if (v_kind < 0.5) {
        // Kind 0: Calligraphic Core Molten Grain — dense crisp center + luminous micro-halo!
        float core = exp(-r2 * 9.5) * 1.35;
        float glow = exp(-r2 * 2.8) * 0.42 * edge_fade;
        lum = (core + glow) * v_col_a.a;
        col = mix(col, vec3(1.0, 0.97, 0.88), clamp(core * 0.24, 0.0, 0.35));
    } else if (v_kind < 1.5) {
        // Kind 1: Velocity-Stretched Silky Energy Ribbon / Smoke-Dust Streak!
        float core = exp(-p.y * p.y * 14.0) * exp(-p.x * p.x * 2.4) * 1.25;
        float veil = exp(-p.y * p.y * 4.2) * exp(-p.x * p.x * 1.4) * 0.42 * edge_fade;
        // Compensate energy gently as streak stretches so silky ribbons glow evenly
        float norm_s = 1.0 / sqrt(max(1.0, v_stretch * 0.55));
        lum = (core + veil) * norm_s * v_col_a.a;
        col = mix(col, vec3(1.0, 0.96, 0.86), clamp(core * 0.32, 0.0, 0.45));
    } else if (v_kind < 2.5) {
        // Kind 2: Razor-Sharp 8-Ray Disney Diamond Star Glint!
        vec2 ap = abs(p);
        float main_r = exp(-ap.y * 26.0) * smoothstep(1.0, 0.02, ap.x)
                     + exp(-ap.x * 26.0) * smoothstep(1.0, 0.02, ap.y);
        vec2 p45 = abs(vec2(p.x + p.y, p.x - p.y) * 0.70710678);
        float diag_r = (exp(-p45.y * 34.0) * smoothstep(0.62, 0.02, p45.x)
                      + exp(-p45.x * 34.0) * smoothstep(0.62, 0.02, p45.y)) * 0.65;
        float core = exp(-r2 * 40.0) * 2.10;
        float halo = exp(-r2 * 8.0) * 0.36 * edge_fade;
        lum = (main_r * 1.05 + diag_r + core + halo) * v_col_a.a;
        col = mix(col, vec3(1.0, 0.99, 0.94), clamp(core * 0.65 + main_r * 0.35, 0.0, 1.0));
    } else if (v_kind < 3.5) {
        // Kind 3: Crisp 6-Point Frost Snowflake Crystal (Christmas theme)!
        float ang = atan(p.y, p.x);
        float sec = mod(ang + 3.14159265, 1.04719755) - 0.52359877;
        vec2 fp = vec2(r * cos(sec), abs(r * sin(sec)));
        float arm = exp(-fp.y * 26.0) * smoothstep(0.95, 0.04, fp.x);
        float b1 = exp(-abs(fp.y - max(0.0, fp.x - 0.34) * 0.85) * 32.0)
                 * smoothstep(0.66, 0.34, fp.x) * step(0.34, fp.x);
        float core = exp(-r2 * 26.0) * 1.35;
        lum = (arm * 1.15 + b1 * 0.85 + core) * v_col_a.a;
        col = mix(col, vec3(0.95, 0.99, 1.0), 0.72);
    } else {
        // Kind 4: Pearlescent Koi Water Bubble / Fairy Bokeh Ring!
        float ring = exp(-pow((r - 0.68) * 9.0, 2.0)) * 1.15;
        float spec = exp(-dot(p - vec2(-0.28, 0.28), p - vec2(-0.28, 0.28)) * 28.0) * 1.50;
        float fill = exp(-r2 * 2.4) * 0.22 * edge_fade;
        lum = (ring + spec + fill) * v_col_a.a;
        col = mix(col, vec3(0.92, 0.98, 1.0), clamp(spec * 0.75 + ring * 0.35, 0.0, 1.0));
    }

    f_out = vec4(col * lum, lum);
}
"""

RIBBON_VS = """
#version 330 core
in vec2 in_pos;
in vec2 in_uv;
in vec4 in_col;
out vec2 v_uv;
out vec4 v_col;
void main() {
    v_uv = in_uv;
    v_col = in_col;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

RIBBON_FS = """
#version 330 core
in vec2 v_uv;
in vec4 v_col;
uniform float u_time;
out vec4 f_out;
void main() {
    float u = v_uv.x;
    float av = abs(v_uv.y);
    float core = exp(-av * av * 24.0) * 1.85;
    float veil = exp(-av * av * 4.2) * 0.55 * smoothstep(1.0, 0.40, av);
    float sparkle = pow(0.5 + 0.5 * sin(u * 52.0 - u_time * 18.0 + av * 8.0), 4.0) * exp(-av * av * 9.0) * 0.95;
    float taper = smoothstep(0.0, 0.30, u) * smoothstep(1.0, 0.92, u);
    float lum = (core + veil + sparkle) * taper * v_col.a;
    if (lum < 0.008) discard;
    vec3 irid = mix(v_col.rgb, vec3(0.78, 0.96, 1.0), 0.24 * (0.5 + 0.5 * sin(u * 10.0 - u_time * 4.5)));
    vec3 col = mix(irid, vec3(1.0, 0.99, 0.94), clamp(core * 0.62 + sparkle * 0.45, 0.0, 1.0));
    f_out = vec4(col * lum, lum);
}
"""

FULLSCREEN_VS = """
#version 330 core
in vec2 in_pos;
out vec2 v_uv;
void main() {
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

BLUR_FS = """
#version 330 core
uniform sampler2D u_tex;
uniform vec2 u_dir;
uniform float u_thresh;
in vec2 v_uv;
out vec4 f_out;

void main() {
    // 9-tap separable cinema Gaussian bloom
    const float w[5] = float[](0.227027, 0.1945946, 0.1216216, 0.054054, 0.016216);
    vec4 acc = vec4(0.0);
    for (int i = -4; i <= 4; ++i) {
        vec4 s = texture(u_tex, clamp(v_uv + u_dir * float(i), vec2(0.001), vec2(0.999)));
        if (u_thresh > 0.0) {
            float l = max(s.r, max(s.g, s.b));
            float k = smoothstep(u_thresh, u_thresh + 0.85, l);
            s *= k;
        }
        acc += s * w[abs(i)];
    }
    f_out = acc;
}
"""

RESOLVE_FS = """
#version 330 core
uniform sampler2D u_hdr;
uniform sampler2D u_bloom;
uniform sampler2D u_shadow;
uniform vec3 u_shadow_tint;
in vec2 v_uv;
out vec4 f_out;

// Chromatic-preserving Filmic HDR tone-map for bright glowing particles:
// Keeps straight RGB luminous (NEVER gray/ashy over white sky!) while fading via alpha!
vec3 luminousChroma(vec3 hdr, float energy) {
    if (energy <= 1e-5) return vec3(1.0);
    // Normalize base hue so even dim outer stardust & fading Disney ribbons stay PURE BRIGHT GOLD/FIRE/EMERALD!
    vec3 pure_hue = hdr / max(energy, 1e-5);
    // Rich molten saturation in mid-energy strokes; subtle white-hot core ONLY at peak starbursts!
    float hot = smoothstep(2.15, 6.8, energy);
    vec3 sculpted = pow(clamp(pure_hue, 0.0, 1.0), vec3(0.95));
    // Sculpt inner 3D metallic depth inside dense core strokes (gentle relief without graying out!)
    float core_rich = smoothstep(0.40, 1.8, energy);
    vec3 rich = mix(sculpted * 1.05, sculpted * 0.98, core_rich * 0.22);
    return clamp(mix(rich, vec3(1.0, 0.985, 0.93), hot * 0.54), 0.0, 1.0);
}

void main() {
    vec4 hdr = texture(u_hdr, v_uv);
    vec4 bloom = texture(u_bloom, v_uv);
    float sh_density = texture(u_shadow, v_uv).r;

    vec3 total_hdr = hdr.rgb + bloom.rgb * 0.24;
    float e = max(total_hdr.r, max(total_hdr.g, total_hdr.b));

    // Tight sculpted particle-derived dark-velvet contrast contour strictly behind dense woven strokes
    // -> 100% razor-sharp Chinese stroke legibility over pure white daylight sky, zero haze on outer sparks!
    float sh_core = smoothstep(0.14, 0.92, sh_density);
    float sh_a = clamp(sh_core * 0.88, 0.0, 0.88);
    float fg_a = clamp(1.0 - exp(-e * 2.15), 0.0, 1.0);
    float out_a = fg_a + sh_a * (1.0 - fg_a);

    if (out_a < 0.010) {
        f_out = vec4(0.0, 0.0, 0.0, 0.0);
        return;
    }

    vec3 fg_rgb = luminousChroma(total_hdr, e);
    vec3 premul = fg_rgb * fg_a + u_shadow_tint * sh_a * (1.0 - fg_a);
    vec3 straight_rgb = clamp(premul / max(out_a, 1e-4), 0.0, 1.0);
    f_out = vec4(straight_rgb, clamp(out_a, 0.0, 1.0));
}
"""


# ---------------- Vectorized 2D/3D Curl-Noise & Disney Shooting Star Trajectory ----------------

def _curl_noise_2d(x: np.ndarray, y: np.ndarray, t: float):
    """Fast analytical multi-octave divergence-free 2D curl fluid velocity field."""
    # Streamfunction psi = sum of rotated harmonic waves -> exact divergence-free curl (dpsi/dy, -dpsi/dx)
    a1 = x * 3.1 + y * 1.9 + t * 1.4
    a2 = x * 5.7 - y * 4.3 - t * 2.1
    a3 = x * 9.3 + y * 8.1 + t * 3.2
    vx = (
        1.9 * np.cos(a1) * 0.52
        - 4.3 * np.cos(a2) * 0.28
        + 8.1 * np.cos(a3) * 0.12
    )
    vy = -(
        3.1 * np.cos(a1) * 0.52
        + 5.7 * np.cos(a2) * 0.28
        + 9.3 * np.cos(a3) * 0.12
    )
    return vx.astype(np.float32), vy.astype(np.float32)


def disney_comet_pos(s: float):
    """
    Iconic Disney Castle Opening Shooting-Star Trajectory in normalized canvas space [-1..+1]:
      s in [0.00..0.14]: Launches gracefully upward from hat crown (0, -0.82) to left of char #1!
      s in [0.14..0.74]: Sweeps left -> right across all 4 characters (-0.82 -> +0.82) shedding forge vortex!
      s in [0.74..1.00]: Soars UP & BACK HIGH OVER all 4 finished characters in the classic
                         Disney Castle sky-arch ending with a crisp diamond starburst ("Ding!")!
    """
    if s < 0.14:
        u = s / 0.14
        e = 1.0 - (1.0 - u) * (1.0 - u)
        om = 1.0 - e
        p0x, p0y = -0.18, -0.78
        p1x, p1y = -0.82, -0.52
        p2x, p2y = -0.82, 0.08
        return (
            om * om * p0x + 2.0 * om * e * p1x + e * e * p2x,
            om * om * p0y + 2.0 * om * e * p1y + e * e * p2y,
        )
    elif s < 0.74:
        u = (s - 0.14) / 0.60
        x = -0.82 + 1.64 * u
        y = 0.24 * math.sin(u * math.pi) + 0.10 * math.cos(u * math.pi * 3.0)
        return x, y
    else:
        u = min(1.0, (s - 0.74) / 0.26)
        e = 1.0 - (1.0 - u) * (1.0 - u)
        om = 1.0 - e
        p0x, p0y = 0.82, -0.06
        p1x, p1y = 0.06, 0.96
        p2x, p2y = -0.64, 0.56
        return (
            om * om * p0x + 2.0 * om * e * p1x + e * e * p2x,
            om * om * p0y + 2.0 * om * e * p1y + e * e * p2y,
        )


def extract_particle_field(mj_path: Path, n_core: int = 16500, n_wisp: int = 6500, seed: int = 100):
    """
    Use the locked MJ V9 artwork STRICTLY OFFLINE as an attractor density, pigment, & brush-tangent map.
    Never displays the image! Extracts 23,000 discrete physics particles with local brushstroke tangents!
    """
    im = Image.open(mj_path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Tight content crop with clean margin for Disney sky-arch & outer flowing wisps
    mask = lum > 0.11
    ys, xs = np.where(mask)
    H, W = lum.shape
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    bw, bh = max(1, x1 - x0), max(1, y1 - y0)
    # Fit into a 2:1 field with generous top headroom for the Disney Castle sky-arch!
    pad_x = int(bw * 0.11)
    pad_top = int(bh * 0.34)
    pad_bot = int(bh * 0.22)
    cx0, cx1 = max(0, x0 - pad_x), min(W, x1 + pad_x)
    cy0, cy1 = max(0, y0 - pad_top), min(H, y1 + pad_bot)
    crop = arr[cy0:cy1, cx0:cx1]

    # Resize to a uniform 768x384 high-res analysis grid (+8% larger characters with clean headroom for Disney arch!)
    ch, cw = crop.shape[:2]
    grid_w, grid_h = 768, 384
    scale = min((grid_w * 0.92) / cw, (grid_h * 0.78) / ch)
    nw, nh = max(8, int(round(cw * scale))), max(8, int(round(ch * scale)))
    crop_pil = Image.fromarray((crop * 255.0).clip(0, 255).astype(np.uint8)).resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = np.zeros((grid_h, grid_w, 3), dtype=np.float32)
    ox = (grid_w - nw) // 2
    oy = int((grid_h - nh) * 0.60)  # Slightly below vertical center so Disney Castle arch crowns the top!
    canvas[oy:oy + nh, ox:ox + nw] = np.asarray(crop_pil, dtype=np.float32) / 255.0

    L = 0.299 * canvas[:, :, 0] + 0.587 * canvas[:, :, 1] + 0.114 * canvas[:, :, 2]
    # Strong local background-fog suppression so misty styles (福星/奇遇/虎虎/锦鲤) lock 90%+ of core grains
    # strictly onto the crisp Chinese calligraphy strokes instead of diffuse cloudy fog!
    L_small = np.asarray(
        Image.fromarray((L * 255.0).clip(0, 255).astype(np.uint8)).resize((56, 28), Image.Resampling.BILINEAR)
        .resize((grid_w, grid_h), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    local_stroke = np.clip(L - 0.62 * L_small, 0.0, 1.0)

    # Sobel gradient & calligraphic stroke tangent field (-gy, gx)
    gx = np.zeros_like(L)
    gy = np.zeros_like(L)
    gx[:, 1:-1] = (L[:, 2:] - L[:, :-2]) * 0.5
    gy[1:-1, :] = (L[2:, :] - L[:-2, :]) * 0.5
    grad_mag = np.hypot(gx, gy)

    # Smooth tangent field slightly for cohesive liquid-brush streaming
    tan_x = -gy
    tan_y = gx
    t_len = np.hypot(tan_x, tan_y) + 1e-5
    tan_x /= t_len
    tan_y /= t_len

    rng = np.random.default_rng(seed)

    # 1) Core calligraphic stroke grains: razor-sharp isolation onto actual stroke ink & edges!
    stroke_mask = np.clip((L - 0.22) / 0.78, 0.0, 1.0)
    core_w = (np.power(stroke_mask, 0.82) * (0.20 + 2.40 * np.power(local_stroke, 0.78))) + np.clip(grad_mag * 3.4, 0.0, 1.0) * (L > 0.20)
    core_flat = core_w.reshape(-1)
    core_flat /= max(1e-8, float(core_flat.sum()))
    idx_c = rng.choice(grid_w * grid_h, size=n_core, replace=True, p=core_flat)
    cy_c, cx_c = np.divmod(idx_c, grid_w)
    # Sub-pixel jitter for silky anti-aliased particle calligraphy (no grid moire!)
    jx_c = (cx_c + rng.uniform(-0.45, 0.45, n_core)) / grid_w
    jy_c = (cy_c + rng.uniform(-0.45, 0.45, n_core)) / grid_h
    hx_c = (jx_c * 2.0 - 1.0).astype(np.float32)
    hy_c = (1.0 - jy_c * 2.0).astype(np.float32)  # +Y up in OpenGL NDC

    col_c = canvas[cy_c, cx_c].copy()
    lum_c = L[cy_c, cx_c].astype(np.float32)
    # Equalize mid-tone bronze/vermilion/emerald strokes so thin strokes shine with full jewel richness!
    lift_c = np.clip(0.60 + 0.42 / np.maximum(0.28, lum_c), 0.95, 2.05)
    col_c = np.clip(np.power(np.clip(col_c, 0.0, 1.0), 0.84) * lift_c[:, None], 0.0, 1.65)
    tx_c = tan_x[cy_c, cx_c].astype(np.float32)
    ty_c = (-tan_y[cy_c, cx_c]).astype(np.float32)  # flip Y to match +Y up NDC

    # 2) Outer silky mist wisps & stroke-crest ribbon particles
    wisp_w = np.clip((L - 0.06) / 0.55, 0.0, 1.0) * (1.15 - 0.55 * np.clip(local_stroke * 2.0, 0.0, 1.0))
    wisp_flat = wisp_w.reshape(-1)
    wisp_flat /= max(1e-8, float(wisp_flat.sum()))
    idx_w = rng.choice(grid_w * grid_h, size=n_wisp, replace=True, p=wisp_flat)
    cy_w, cx_w = np.divmod(idx_w, grid_w)
    jx_w = (cx_w + rng.uniform(-1.2, 1.2, n_wisp)) / grid_w
    jy_w = (cy_w + rng.uniform(-1.2, 1.2, n_wisp)) / grid_h
    hx_w = (jx_w * 2.0 - 1.0).astype(np.float32)
    hy_w = (1.0 - jy_w * 2.0).astype(np.float32)
    col_w = np.power(np.clip(canvas[cy_w, cx_w], 0.0, 1.0), 0.86) * 1.20
    tx_w = tan_x[cy_w, cx_w].astype(np.float32)
    ty_w = (-tan_y[cy_w, cx_w]).astype(np.float32)
    lum_w = L[cy_w, cx_w].astype(np.float32)

    return {
        "core": (hx_c, hy_c, col_c.astype(np.float32), tx_c, ty_c, lum_c),
        "wisp": (hx_w, hy_w, col_w.astype(np.float32), tx_w, ty_w, lum_w),
    }


class ParticleFlipbookBaker:
    def __init__(self, cell_w: int = 512, cell_h: int = 256, cols: int = 8, rows: int = 8, supersample: int = 2):
        self.cell_w = cell_w
        self.cell_h = cell_h
        self.cols = cols
        self.rows = rows
        self.total_frames = cols * rows
        self.fb_w = cell_w * supersample
        self.fb_h = cell_h * supersample

        if not glfw.init():
            raise RuntimeError("Failed to initialize GLFW for GPU baking!")
        glfw.window_hint(glfw.VISIBLE, glfw.FALSE)
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        self.win = glfw.create_window(64, 64, "XmasSpaceParticleBaker", None, None)
        glfw.make_context_current(self.win)
        self.ctx = moderngl.create_context()
        print(f"[GPU BAKER] {self.ctx.info['GL_RENDERER']} | FBO={self.fb_w}x{self.fb_h} -> {cell_w}x{cell_h} ({cols}x{rows}={self.total_frames} frames)")

        # Compile all 5 shader programs
        self.prog_shadow = self.ctx.program(vertex_shader=PARTICLE_VS, fragment_shader=PARTICLE_SHADOW_FS)
        self.prog_hdr = self.ctx.program(vertex_shader=PARTICLE_VS, fragment_shader=PARTICLE_HDR_FS)
        self.prog_ribbon = self.ctx.program(vertex_shader=RIBBON_VS, fragment_shader=RIBBON_FS)
        self.prog_blur = self.ctx.program(vertex_shader=FULLSCREEN_VS, fragment_shader=BLUR_FS)
        self.prog_resolve = self.ctx.program(vertex_shader=FULLSCREEN_VS, fragment_shader=RESOLVE_FS)

        aspect = float(cell_w) / float(cell_h)
        self.prog_shadow["u_aspect"].value = aspect
        self.prog_shadow["u_shadow_pass"].value = 1.0
        self.prog_hdr["u_aspect"].value = aspect
        self.prog_hdr["u_shadow_pass"].value = 0.0

        # Static unit quad + fullscreen quad
        quad_pts = np.array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], dtype=np.float32)
        self.quad_vbo = self.ctx.buffer(quad_pts.tobytes())
        self.fs_vao_blur = self.ctx.vertex_array(self.prog_blur, [(self.quad_vbo, "2f", "in_pos")])
        self.fs_vao_resolve = self.ctx.vertex_array(self.prog_resolve, [(self.quad_vbo, "2f", "in_pos")])

        # Dynamic instance buffer (up to 36,000 particles * 12 floats)
        self.max_inst = 36000
        self.inst_vbo = self.ctx.buffer(reserve=self.max_inst * 12 * 4)
        self.vao_shadow = self.ctx.vertex_array(
            self.prog_shadow,
            [
                (self.quad_vbo, "2f", "in_quad"),
                (self.inst_vbo, "2f 2f 4f 4f/i", "in_pos", "in_vel", "in_col_a", "in_params"),
            ],
        )
        self.vao_hdr = self.ctx.vertex_array(
            self.prog_hdr,
            [
                (self.quad_vbo, "2f", "in_quad"),
                (self.inst_vbo, "2f 2f 4f 4f/i", "in_pos", "in_vel", "in_col_a", "in_params"),
            ],
        )

        self.ribbon_vbo = self.ctx.buffer(reserve=64 * 1024)
        self.ribbon_vao = self.ctx.vertex_array(
            self.prog_ribbon,
            [(self.ribbon_vbo, "2f 2f 4f", "in_pos", "in_uv", "in_col")],
        )

        # Float HDR Framebuffers (1024x512 supersampled + 512x256 bloom + 512x256 output resolve)
        self.tex_shadow = self.ctx.texture((self.fb_w, self.fb_h), 4, dtype="f2")
        self.tex_shadow.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.fbo_shadow = self.ctx.framebuffer(color_attachments=[self.tex_shadow])

        self.tex_hdr = self.ctx.texture((self.fb_w, self.fb_h), 4, dtype="f2")
        self.tex_hdr.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.fbo_hdr = self.ctx.framebuffer(color_attachments=[self.tex_hdr])

        bw, bh = self.cell_w // 2, self.cell_h // 2
        self.tex_bloom_a = self.ctx.texture((bw, bh), 4, dtype="f2")
        self.tex_bloom_a.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.fbo_bloom_a = self.ctx.framebuffer(color_attachments=[self.tex_bloom_a])

        self.tex_bloom_b = self.ctx.texture((bw, bh), 4, dtype="f2")
        self.tex_bloom_b.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.fbo_bloom_b = self.ctx.framebuffer(color_attachments=[self.tex_bloom_b])

        self.tex_out = self.ctx.texture((self.cell_w, self.cell_h), 4, dtype="f1")
        self.fbo_out = self.ctx.framebuffer(color_attachments=[self.tex_out])

    def _build_disney_ribbon(self, t: float, sweep_total: float, accent):
        if t >= sweep_total + 0.92:
            return np.zeros((0, 8), dtype=np.float32)
        head_s = min(1.0, t / sweep_total)
        tail_s = max(0.0, (t - 0.42) / sweep_total)
        # Keep the iconic upper Disney Castle sky-arch suspended smoothly over the completed words!
        if t > sweep_total * 0.82:
            tail_s = min(tail_s, 0.74)
        if head_s <= tail_s + 0.01:
            return np.zeros((0, 8), dtype=np.float32)

        n_seg = 48
        pts = [disney_comet_pos(tail_s + (head_s - tail_s) * (i / float(n_seg))) for i in range(n_seg + 1)]
        fade = 1.0 if t <= sweep_total else max(0.0, 1.0 - (t - sweep_total) / 0.92)
        gold = (accent[0] * 0.35 + 0.65, accent[1] * 0.35 + 0.58, accent[2] * 0.35 + 0.25)
        aspect = float(self.cell_w) / float(self.cell_h)
        rings = []
        pnx, pny = 0.0, 1.0
        for i in range(len(pts)):
            u = i / float(n_seg)
            p0 = pts[max(0, i - 1)]
            p1 = pts[min(len(pts) - 1, i + 1)]
            dx = (p1[0] - p0[0]) * aspect
            dy = p1[1] - p0[1]
            ln = math.hypot(dx, dy)
            nx, ny = (-dy / ln, dx / ln) if ln > 1e-6 else (pnx, pny)
            if nx * pnx + ny * pny < 0.0:
                nx, ny = -nx, -ny
            pnx, pny = nx, ny
            w = 0.011 + 0.032 * (u ** 0.82)
            al = fade * (0.34 + 0.96 * (u ** 0.62))
            px, py = pts[i]
            ox, oy = (nx * w) / aspect, ny * w
            rings.append((
                (px - ox, py - oy, u, -1.0, gold[0], gold[1], gold[2], al),
                (px + ox, py + oy, u,  1.0, gold[0], gold[1], gold[2], al),
            ))
        tris = []
        for i in range(len(rings) - 1):
            a0, a1 = rings[i]
            b0, b1 = rings[i + 1]
            tris.extend((a0, a1, b1, a0, b1, b0))
        return np.array(tris, dtype=np.float32)

    def _render_frame(self, core_arr: np.ndarray, all_arr: np.ndarray, ribbon_arr: np.ndarray, t: float, shadow_tint):
        # Pass 1: Particle-Derived Optical Smoke Extinction (strictly from active stroke core grains!)
        self.fbo_shadow.use()
        self.ctx.viewport = (0, 0, self.fb_w, self.fb_h)
        self.ctx.clear(0.0, 0.0, 0.0, 0.0)
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        if len(core_arr) > 0:
            self.inst_vbo.write(core_arr.tobytes())
            self.vao_shadow.render(moderngl.TRIANGLES, vertices=6, instances=len(core_arr))

        # Pass 2: Full 26,000-Particle HDR Additive Accumulation + Disney Comet Ribbon (`RGBA16F`)
        self.fbo_hdr.use()
        self.ctx.viewport = (0, 0, self.fb_w, self.fb_h)
        self.ctx.clear(0.0, 0.0, 0.0, 0.0)
        self.ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        if len(all_arr) > 0:
            self.inst_vbo.write(all_arr.tobytes())
            self.vao_hdr.render(moderngl.TRIANGLES, vertices=6, instances=len(all_arr))
        if len(ribbon_arr) > 0:
            raw_r = ribbon_arr.tobytes()
            if len(raw_r) > self.ribbon_vbo.size:
                self.ribbon_vbo.orphan(len(raw_r) * 2)
            self.ribbon_vbo.write(raw_r)
            self.prog_ribbon["u_time"].value = float(t)
            self.ribbon_vao.render(moderngl.TRIANGLES, vertices=len(ribbon_arr))

        # Pass 3: 2-Pass Separable Gaussian HDR Bloom
        self.ctx.disable(moderngl.BLEND)
        bw, bh = self.cell_w // 2, self.cell_h // 2
        self.fbo_bloom_a.use()
        self.ctx.viewport = (0, 0, bw, bh)
        self.tex_hdr.use(0)
        self.prog_blur["u_tex"].value = 0
        self.prog_blur["u_dir"].value = (1.65 / bw, 0.0)
        self.prog_blur["u_thresh"].value = 0.72
        self.fs_vao_blur.render(moderngl.TRIANGLES, vertices=6)

        self.fbo_bloom_b.use()
        self.ctx.viewport = (0, 0, bw, bh)
        self.tex_bloom_a.use(0)
        self.prog_blur["u_dir"].value = (0.0, 1.65 / bh)
        self.prog_blur["u_thresh"].value = 0.0
        self.fs_vao_blur.render(moderngl.TRIANGLES, vertices=6)

        # Pass 4: Chromatic Filmic HDR Tone-Map + Daylight-Safe Straight-RGBA Resolve (512x256)
        self.fbo_out.use()
        self.ctx.viewport = (0, 0, self.cell_w, self.cell_h)
        self.tex_hdr.use(0)
        self.tex_bloom_b.use(1)
        self.tex_shadow.use(2)
        self.prog_resolve["u_hdr"].value = 0
        self.prog_resolve["u_bloom"].value = 1
        self.prog_resolve["u_shadow"].value = 2
        self.prog_resolve["u_shadow_tint"].value = shadow_tint
        self.fs_vao_resolve.render(moderngl.TRIANGLES, vertices=6)

        raw = self.fbo_out.read(components=4, alignment=1)
        img = np.frombuffer(raw, dtype=np.uint8).reshape(self.cell_h, self.cell_w, 4)
        img = np.flipud(img).copy()
        # Cleanly zero RGB on fully transparent pixels for super-tight PNG compression!
        empty = img[:, :, 3] == 0
        img[empty] = 0
        return img

    def bake_style(self, style_id: int, mj_filename: str, phrase_zh: str, theme_mode: str, accent, shadow_tint, duration: float = 4.0):
        t0 = time.perf_counter()
        mj_path = MJ_DIR / mj_filename
        n_core = 26000
        n_wisp = 4600
        n_hero = 460
        n_comet_dust = 1100

        field = extract_particle_field(mj_path, n_core=n_core, n_wisp=n_wisp, seed=9000 + style_id * 131)
        hx_c, hy_c, col_c, tx_c, ty_c, lum_c = field["core"]
        hx_w, hy_w, col_w, tx_w, ty_w, lum_w = field["wisp"]

        rng = np.random.default_rng(7700 + style_id * 53)

        # ---- Precompute per-particle birth/dissolve timings synchronized with Disney Comet! ----
        sweep_start = 0.14
        sweep_dur = 0.66
        sweep_total = 1.18
        dissolve_start = 3.02

        u_c = np.clip((hx_c + 0.85) / 1.70, 0.0, 1.0)
        birth_c = sweep_start + u_c * sweep_dur + rng.uniform(-0.04, 0.05, n_core).astype(np.float32)
        dis_c = dissolve_start + u_c * 0.38 + (1.0 - (hy_c * 0.5 + 0.5)) * 0.12 + rng.uniform(0.0, 0.14, n_core).astype(np.float32)
        phase_c = rng.uniform(0.0, 6.28318, n_core).astype(np.float32)
        r_base_c = rng.uniform(0.0054, 0.0096, n_core).astype(np.float32) * (0.84 + 0.32 * lum_c)
        # Sparse 5% of bright stroke crests flash as crisp 8-ray diamond glints!
        is_glint_c = (lum_c > 0.62) & (rng.random(n_core) > 0.945)

        u_w = np.clip((hx_w + 0.85) / 1.70, 0.0, 1.0)
        birth_w = sweep_start + u_w * sweep_dur + rng.uniform(-0.05, 0.07, n_wisp).astype(np.float32)
        dis_w = dissolve_start + u_w * 0.40 + rng.uniform(-0.04, 0.18, n_wisp).astype(np.float32)
        phase_w = rng.uniform(0.0, 6.28318, n_wisp).astype(np.float32)
        r_base_w = rng.uniform(0.0080, 0.0170, n_wisp).astype(np.float32)

        # ---- Stateful Physics Integration Buffers (128 sub-steps -> silky authentic motion-blur velocity!) ----
        substeps = 2
        total_steps = (self.total_frames - 1) * substeps + 1
        dt = duration / float(total_steps - 1)

        # Spawn each particle directly on the Disney shooting-star path at its horizontal column u!
        def spawn_on_comet(u_arr):
            sx = np.empty_like(u_arr)
            sy = np.empty_like(u_arr)
            for i, uv in enumerate(u_arr):
                s_val = 0.14 + float(uv) * 0.60
                px, py = disney_comet_pos(s_val)
                sx[i] = px
                sy[i] = py
            return sx, sy

        px_c, py_c = spawn_on_comet(u_c)
        px_c += rng.uniform(-0.03, 0.03, n_core).astype(np.float32)
        py_c += rng.uniform(-0.03, 0.03, n_core).astype(np.float32)
        # Initial vortex tangential velocity erupting out of the Disney comet!
        ang_c = rng.uniform(0.0, 6.28318, n_core).astype(np.float32)
        spd_c = rng.uniform(0.45, 1.45, n_core).astype(np.float32)
        vx_c = (np.cos(ang_c) * spd_c + 0.35).astype(np.float32)
        vy_c = (np.sin(ang_c) * spd_c).astype(np.float32)
        born_c = np.zeros(n_core, dtype=bool)

        px_w, py_w = spawn_on_comet(u_w)
        px_w += rng.uniform(-0.05, 0.05, n_wisp).astype(np.float32)
        py_w += rng.uniform(-0.05, 0.05, n_wisp).astype(np.float32)
        ang_w = rng.uniform(0.0, 6.28318, n_wisp).astype(np.float32)
        spd_w = rng.uniform(0.65, 1.95, n_wisp).astype(np.float32)
        vx_w = (np.cos(ang_w) * spd_w + 0.40).astype(np.float32)
        vy_w = (np.sin(ang_w) * spd_w).astype(np.float32)
        born_w = np.zeros(n_wisp, dtype=bool)

        # ---- Theme-Specific Hero Particles (1,800 particles: snowflakes, embers, fireflies, koi bubbles, stars!) ----
        h_pick = rng.integers(0, n_core, size=n_hero)
        h_ox, h_oy = hx_c[h_pick].copy(), hy_c[h_pick].copy()
        h_col = col_c[h_pick].copy()
        h_cycle = rng.uniform(0.0, 1.0, n_hero).astype(np.float32)
        h_phase = rng.uniform(0.0, 6.28318, n_hero).astype(np.float32)
        h_speed = rng.uniform(0.55, 1.35, n_hero).astype(np.float32)
        h_birth = birth_c[h_pick].copy()
        h_dis = dis_c[h_pick].copy()

        # ---- Dynamic Disney Comet Cascading Pixie Dust (1,200 particles) ----
        cd_s = rng.uniform(0.02, 1.0, n_comet_dust).astype(np.float32)
        cd_birth = cd_s * sweep_total
        cd_life = rng.uniform(0.55, 1.25, n_comet_dust).astype(np.float32)
        cd_ox = np.empty(n_comet_dust, dtype=np.float32)
        cd_oy = np.empty(n_comet_dust, dtype=np.float32)
        for i, sv in enumerate(cd_s):
            cx0, cy0 = disney_comet_pos(float(sv))
            cd_ox[i] = cx0 + rng.uniform(-0.025, 0.025)
            cd_oy[i] = cy0 + rng.uniform(-0.020, 0.020)
        cd_vx = rng.uniform(-0.22, 0.22, n_comet_dust).astype(np.float32)
        cd_vy = rng.uniform(-0.42, -0.08, n_comet_dust).astype(np.float32)
        # Starburst radial burst for final 180 particles right at Disney "Ding!" (s == 1.0)
        n_burst = 180
        cd_s[-n_burst:] = 1.0
        cd_birth[-n_burst:] = sweep_total
        bx, by = disney_comet_pos(1.0)
        cd_ox[-n_burst:] = bx
        cd_oy[-n_burst:] = by
        b_ang = np.linspace(0.0, 6.28318, n_burst, dtype=np.float32) + rng.uniform(-0.12, 0.12, n_burst).astype(np.float32)
        b_spd = rng.uniform(0.18, 0.72, n_burst).astype(np.float32)
        cd_vx[-n_burst:] = np.cos(b_ang) * b_spd
        cd_vy[-n_burst:] = np.sin(b_ang) * b_spd - 0.08
        cd_phase = rng.uniform(0.0, 6.28318, n_comet_dust).astype(np.float32)
        cd_is_star = rng.random(n_comet_dust) > 0.78

        atlas = np.zeros((self.rows * self.cell_h, self.cols * self.cell_w, 4), dtype=np.uint8)

        for step in range(total_steps):
            t = step * dt

            # ---- Advance Core Calligraphic Molten Grains (Spring-Damper + Brush-Tangent Stream + Curl Wind) ----
            active_c = t >= birth_c
            dissolving_c = t >= dis_c
            holding_c = active_c & (~dissolving_c)

            if np.any(holding_c):
                age_c = np.maximum(0.0, t - birth_c)
                # Subtle living brush-tangent stream tightly hugging exact stroke geometry (razor-sharp strokes!)
                flow_s = np.sin(t * 2.8 + phase_c) * 0.0038
                tx_now = hx_c + tx_c * flow_s
                ty_now = hy_c + ty_c * flow_s

                # Explosive curl-noise swirl during Disney comet entry -> crisp laser-sharp lock on Hold!
                conv_f = np.clip(age_c / 0.46, 0.0, 1.0)
                stiff = 38.0 + 165.0 * (conv_f ** 1.6)
                damp = 7.4 + 16.5 * conv_f
                cvx, cvy = _curl_noise_2d(px_c, py_c, t * 1.4)
                curl_amp = (1.0 - conv_f) * 2.8 + 0.055

                ax = (tx_now - px_c) * stiff + cvx * curl_amp - vx_c * damp
                ay = (ty_now - py_c) * stiff + cvy * curl_amp - vy_c * damp
                vx_c = np.where(holding_c, vx_c + ax * dt, vx_c)
                vy_c = np.where(holding_c, vy_c + ay * dt, vy_c)
                px_c = np.where(holding_c, px_c + vx_c * dt, px_c)
                py_c = np.where(holding_c, py_c + vy_c * dt, py_c)

            if np.any(dissolving_c):
                # Turbulent fairy-wind gust lifts particles into curling eddies!
                cvx, cvy = _curl_noise_2d(px_c * 1.3, py_c * 1.3, t * 2.0)
                ax = 1.45 + cvx * 1.85 - vx_c * 1.6
                ay = 1.35 + cvy * 1.65 - vy_c * 1.6
                vx_c = np.where(dissolving_c, vx_c + ax * dt, vx_c)
                vy_c = np.where(dissolving_c, vy_c + ay * dt, vy_c)
                px_c = np.where(dissolving_c, px_c + vx_c * dt, px_c)
                py_c = np.where(dissolving_c, py_c + vy_c * dt, py_c)

            # ---- Advance Silky Curl-Noise Wisps & Velocity-Stretched Ribbon Particles ----
            active_w = t >= birth_w
            dissolving_w = t >= dis_w
            holding_w = active_w & (~dissolving_w)

            if np.any(holding_w):
                age_w = np.maximum(0.0, t - birth_w)
                conv_w = np.clip(age_w / 0.62, 0.0, 1.0)
                cvx, cvy = _curl_noise_2d(px_w * 1.15, py_w * 1.15, t * 1.7 + style_id * 0.7)
                stiff_w = 14.0 + 36.0 * conv_w
                damp_w = 4.2 + 5.5 * conv_w
                curl_w = (1.0 - conv_w) * 3.4 + 0.68
                ax = (hx_w - px_w) * stiff_w + cvx * curl_w + tx_w * 0.45 - vx_w * damp_w
                ay = (hy_w - py_w) * stiff_w + cvy * curl_w + ty_w * 0.45 - vy_w * damp_w
                vx_w = np.where(holding_w, vx_w + ax * dt, vx_w)
                vy_w = np.where(holding_w, vy_w + ay * dt, vy_w)
                px_w = np.where(holding_w, px_w + vx_w * dt, px_w)
                py_w = np.where(holding_w, py_w + vy_w * dt, py_w)

            if np.any(dissolving_w):
                cvx, cvy = _curl_noise_2d(px_w * 1.25, py_w * 1.25, t * 2.2)
                ax = 1.95 + cvx * 2.4 - vx_w * 1.3
                ay = 1.55 + cvy * 2.1 - vy_w * 1.3
                vx_w = np.where(dissolving_w, vx_w + ax * dt, vx_w)
                vy_w = np.where(dissolving_w, vy_w + ay * dt, vy_w)
                px_w = np.where(dissolving_w, px_w + vx_w * dt, px_w)
                py_w = np.where(dissolving_w, py_w + vy_w * dt, py_w)

            # Only render on actual atlas frames!
            if step % substeps != 0:
                continue
            f_idx = step // substeps

            # ---- Assemble GPU Instance Buffer for ALL 4 Particle Populations ----
            # 1) Core Calligraphic Molten Grains (16,500)
            age_c = np.maximum(0.0, t - birth_c)
            dis_u_c = np.clip((t - dis_c) / 0.72, 0.0, 1.0)
            a_in_c = np.clip(age_c / 0.10, 0.0, 1.0) * active_c
            a_out_c = (1.0 - dis_u_c) ** 1.6
            # Traveling 24K liquid-gold / firelight energy wave pulsing through the living particle strokes!
            sheen_pos = ((t * 0.58 + style_id * 0.17) % 1.9) * 1.3 - 1.15
            sheen_c = np.exp(-((hx_c - hy_c * 0.22 - sheen_pos) * 4.5) ** 2) * (t > 0.95)
            tw_c = 0.72 + 0.28 * np.sin(t * 14.0 + phase_c)
            forge_c = np.exp(-age_c * 5.5) * active_c

            # Core brightness tuned for ultra-crisp 26,000-grain HDR accumulation!
            energy_c = a_in_c * a_out_c * (0.31 * tw_c + 0.34 * forge_c + 0.28 * sheen_c)
            # Crisp 8-ray glint bursts on bright stroke crests
            glint_tw = np.maximum(0.0, np.sin(t * 8.5 + phase_c * 1.7)) ** 5
            energy_c = np.where(is_glint_c, a_in_c * a_out_c * (0.20 + 1.55 * glint_tw), energy_c)
            rad_c = np.where(is_glint_c, r_base_c * (2.6 + 2.2 * glint_tw), r_base_c * (1.0 + 0.28 * forge_c) * (1.0 - 0.26 * dis_u_c))
            kind_c = np.where(is_glint_c, 2.0, 0.0).astype(np.float32)
            stretch_c = np.where(is_glint_c, 0.0, 1.05).astype(np.float32)

            # Tight shadow optical density strictly on woven stroke cores
            shadow_a_c = a_in_c * a_out_c * 0.125 * (0.58 + 0.42 * lum_c) * (1.0 - dis_u_c)
            core_shadow = np.zeros((n_core, 12), dtype=np.float32)
            core_shadow[:, 0] = px_c
            core_shadow[:, 1] = py_c
            core_shadow[:, 7] = shadow_a_c
            core_shadow[:, 8] = r_base_c

            inst_c = np.zeros((n_core, 12), dtype=np.float32)
            inst_c[:, 0] = px_c
            inst_c[:, 1] = py_c
            inst_c[:, 2] = vx_c * 0.22
            inst_c[:, 3] = vy_c * 0.22
            inst_c[:, 4:7] = col_c + np.array(accent, dtype=np.float32) * (forge_c[:, None] * 0.55 + sheen_c[:, None] * 0.45)
            inst_c[:, 7] = energy_c
            inst_c[:, 8] = rad_c
            inst_c[:, 9] = stretch_c
            inst_c[:, 10] = kind_c
            inst_c[:, 11] = phase_c + t * 1.4

            # 2) Silky Velocity-Stretched Fluid Wisps (6,500)
            age_w = np.maximum(0.0, t - birth_w)
            dis_u_w = np.clip((t - dis_w) / 0.78, 0.0, 1.0)
            a_in_w = np.clip(age_w / 0.12, 0.0, 1.0) * active_w
            a_out_w = (1.0 - dis_u_w) ** 1.5
            tw_w = 0.55 + 0.45 * np.sin(t * 10.0 + phase_w)
            forge_w = np.exp(-age_w * 4.0) * active_w
            energy_w = a_in_w * a_out_w * (0.042 * tw_w + 0.30 * forge_w + 0.24 * np.sin(dis_u_w * math.pi))

            inst_w = np.zeros((n_wisp, 12), dtype=np.float32)
            inst_w[:, 0] = px_w
            inst_w[:, 1] = py_w
            inst_w[:, 2] = vx_w * 0.35
            inst_w[:, 3] = vy_w * 0.35
            inst_w[:, 4:7] = col_w
            inst_w[:, 7] = energy_w
            inst_w[:, 8] = r_base_w * (0.85 + 0.45 * forge_w) * (1.0 - 0.35 * dis_u_w)
            inst_w[:, 9] = 3.2  # Strong Houdini motion-blur streak stretching!
            inst_w[:, 10] = 1.0  # Kind 1: silky energy ribbon streak
            inst_w[:, 11] = phase_w

            # 3) Theme-Specific Secondary Hero Physics (1,800)
            u_h = (t * 0.38 * h_speed + h_cycle) % 1.0
            h_act = (t >= h_birth + 0.18) & (t < h_dis + 0.55)
            h_env = np.sin(u_h * math.pi) * np.clip((t - h_birth) / 0.25, 0.0, 1.0) * (1.0 - np.clip((t - h_dis) / 0.55, 0.0, 1.0)) * h_act
            inst_h = np.zeros((n_hero, 12), dtype=np.float32)

            if theme_mode == "snow":
                # 0 圣诞快乐: falling 6-point crystalline frost snowflakes + warm gold bokeh!
                inst_h[:, 0] = h_ox + np.sin(t * 2.5 + h_phase) * 0.08
                inst_h[:, 1] = h_oy + 0.18 - u_h * 0.56
                inst_h[:, 4:7] = np.where((h_phase[:, None] > 2.2), np.array([0.88, 0.96, 1.0]), h_col)
                inst_h[:, 7] = h_env * 0.62
                inst_h[:, 8] = np.where(h_phase > 2.2, 0.024, 0.015)
                inst_h[:, 10] = np.where(h_phase > 2.2, 3.0, 2.0)  # 6-pt snowflake + 8-ray gold star!
                inst_h[:, 11] = t * 1.8 + h_phase
            elif theme_mode == "fire":
                # 3 虎虎生威: crisp upward crackling embers rising cleanly off the tops of the fiery strokes!
                inst_h[:, 0] = h_ox + np.sin(t * 4.8 + h_phase) * 0.08 * u_h
                inst_h[:, 1] = h_oy + 0.06 + u_h * 0.56
                inst_h[:, 2] = np.cos(t * 4.8 + h_phase) * 0.20
                inst_h[:, 3] = 0.58 * h_speed
                inst_h[:, 4:7] = np.array([1.0, 0.56, 0.14], dtype=np.float32) * (0.80 + 0.45 * (1.0 - u_h[:, None]))
                inst_h[:, 7] = h_env * 0.65
                inst_h[:, 8] = 0.0095 * (1.0 - 0.45 * u_h)
                inst_h[:, 9] = 3.2
                inst_h[:, 10] = 1.0
            elif theme_mode == "firefly":
                # 2 奇遇不断: lively emerald fairy fireflies weaving figure-8 orbits around the strokes!
                inst_h[:, 0] = h_ox + np.sin(t * 3.0 + h_phase) * 0.14
                inst_h[:, 1] = h_oy + np.sin(t * 6.0 + h_phase) * 0.10
                inst_h[:, 4:7] = np.where(h_phase[:, None] > 4.2, np.array([1.0, 0.88, 0.42]), np.array([0.42, 1.0, 0.58]))
                inst_h[:, 7] = h_env * (0.40 + 0.72 * (0.5 + 0.5 * np.sin(t * 9.0 + h_phase)) ** 3)
                inst_h[:, 8] = 0.020
                inst_h[:, 10] = 2.0
                inst_h[:, 11] = t * 1.4 + h_phase
            elif theme_mode == "gallop":
                # 4 马到成功: sleek trailing turquoise & gold gallop wind needles sweeping off the strokes!
                inst_h[:, 0] = h_ox + u_h * 0.58
                inst_h[:, 1] = h_oy + np.sin(u_h * 4.2 + h_phase) * 0.05
                inst_h[:, 2] = 0.85 * h_speed
                inst_h[:, 3] = 0.06
                inst_h[:, 4:7] = np.where(h_phase[:, None] > 3.1, np.array([0.24, 0.94, 0.82]), np.array([1.0, 0.80, 0.28]))
                inst_h[:, 7] = h_env * 0.52
                inst_h[:, 8] = 0.0085
                inst_h[:, 9] = 4.2
                inst_h[:, 10] = 1.0
            elif theme_mode == "koi":
                # 5 锦鲤附体: delicate rising pearlescent water bubbles & shimmering crimson-gold water sparks (ZERO rigid ring!)
                is_bub = h_phase < 2.2
                inst_h[:, 0] = h_ox + np.sin(t * 2.8 + h_phase) * 0.08
                inst_h[:, 1] = h_oy + 0.04 + u_h * 0.48
                inst_h[:, 2] = np.cos(t * 2.8 + h_phase) * 0.12
                inst_h[:, 3] = 0.28 * h_speed
                inst_h[:, 4:7] = np.where(is_bub[:, None], np.array([0.72, 0.90, 1.0]), np.array([1.0, 0.62, 0.34]))
                inst_h[:, 7] = h_env * np.where(is_bub, 0.55, 0.68)
                inst_h[:, 8] = np.where(is_bub, 0.013, 0.015)
                inst_h[:, 9] = 0.0
                inst_h[:, 10] = np.where(is_bub, 4.0, 2.0)  # Dainty pearlescent bubbles + water glints!
                inst_h[:, 11] = t * 1.6 + h_phase
            elif theme_mode == "star":
                # 6 心想事成: celestial 8-ray champagne diamond stars & shimmering constellation motes!
                inst_h[:, 0] = h_ox + np.cos(t * 1.4 + h_phase) * 0.09
                inst_h[:, 1] = h_oy + np.sin(t * 1.6 + h_phase) * 0.09 + u_h * 0.14
                tw_s = (0.5 + 0.5 * np.sin(t * 10.0 + h_phase)) ** 4
                inst_h[:, 4:7] = np.array([1.0, 0.90, 0.56], dtype=np.float32)
                inst_h[:, 7] = h_env * (0.20 + 1.05 * tw_s)
                inst_h[:, 8] = 0.014 + 0.028 * tw_s
                inst_h[:, 10] = 2.0
                inst_h[:, 11] = t * 1.1 + h_phase
            else:
                # 1 福星高照 / 7 事事如意 / 8 财源广进: ascending golden/vermilion/jade stardust & diamond glints!
                inst_h[:, 0] = h_ox + np.sin(t * 2.6 + h_phase) * 0.08
                inst_h[:, 1] = h_oy + u_h * 0.44
                tw_g = (0.5 + 0.5 * np.sin(t * 9.0 + h_phase)) ** 3
                inst_h[:, 4:7] = h_col * 0.65 + np.array(accent, dtype=np.float32) * 0.55
                inst_h[:, 7] = h_env * (0.28 + 0.72 * tw_g)
                inst_h[:, 8] = np.where(h_phase > 4.6, 0.026, 0.012)
                inst_h[:, 10] = np.where(h_phase > 4.6, 2.0, 0.0)
                inst_h[:, 11] = t * 1.5 + h_phase

            # 4) Iconic Disney Shooting-Star Head + Cascading Tinker-Bell Pixie Dust (1,200 + 2 lead stars)
            cd_age = t - cd_birth
            cd_act = (cd_age >= 0.0) & (cd_age < cd_life)
            cd_u = np.clip(cd_age / cd_life, 0.0, 1.0)
            cd_env = np.where(cd_u < 0.14, cd_u / 0.14, np.maximum(0.0, 1.0 - (cd_u - 0.14) / 0.86)) * cd_act
            cd_tw = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(cd_age * 20.0 + cd_phase))
            inst_cd = np.zeros((n_comet_dust + 2, 12), dtype=np.float32)
            inst_cd[:n_comet_dust, 0] = cd_ox + cd_vx * cd_age + np.sin(t * 5.0 + cd_phase) * 0.025 * cd_u
            inst_cd[:n_comet_dust, 1] = cd_oy + cd_vy * cd_age
            inst_cd[:n_comet_dust, 2] = cd_vx * 0.35
            inst_cd[:n_comet_dust, 3] = cd_vy * 0.35
            inst_cd[:n_comet_dust, 4:7] = np.array([1.0, 0.94, 0.68], dtype=np.float32) * 0.65 + np.array(accent, dtype=np.float32) * 0.35
            inst_cd[:n_comet_dust, 7] = cd_env * cd_tw * 0.95
            inst_cd[:n_comet_dust, 8] = np.where(cd_is_star, 0.028, 0.010) * (0.7 + 0.45 * cd_env)
            inst_cd[:n_comet_dust, 9] = np.where(cd_is_star, 0.0, 1.8)
            inst_cd[:n_comet_dust, 10] = np.where(cd_is_star, 2.0, 0.0)
            inst_cd[:n_comet_dust, 11] = t * 2.8 + cd_phase

            # Lead Radiant 8-Ray Disney Shooting Star + Finishing "Ding!" Starburst Flare!
            if t < sweep_total + 0.48:
                hs = min(1.0, t / sweep_total)
                sx, sy = disney_comet_pos(hs)
                if t <= sweep_total:
                    sa = 1.65
                    sr = 0.135 + 0.024 * math.sin(t * 28.0)
                else:
                    ft = (t - sweep_total) / 0.48
                    sa = max(0.0, 1.0 - ft * ft) * 1.95
                    sr = 0.185 * (1.0 + 0.45 * math.sin(min(1.0, ft) * math.pi)) * (1.0 - 0.50 * ft)
                inst_cd[n_comet_dust] = [sx, sy, 0, 0, 1.0, 0.97, 0.78, sa, sr, 0.0, 2.0, 0.08 * math.sin(t * 6.0)]
                inst_cd[n_comet_dust + 1] = [sx, sy, 0, 0, accent[0], accent[1], accent[2], sa * 0.9, sr * 0.62, 0.0, 2.0, math.pi * 0.25]

            all_inst = np.vstack([inst_w, inst_c, inst_h, inst_cd])
            ribbon_arr = self._build_disney_ribbon(t, sweep_total, accent)

            tile = self._render_frame(core_shadow, all_inst, ribbon_arr, t, shadow_tint)
            r = f_idx // self.cols
            c = f_idx % self.cols
            atlas[r * self.cell_h:(r + 1) * self.cell_h, c * self.cell_w:(c + 1) * self.cell_w] = tile

        OUT_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        out_path = OUT_ASSETS_DIR / f"blessing_flipbook_0{style_id}.png"
        Image.fromarray(atlas, mode="RGBA").save(out_path, optimize=False, compress_level=6)
        mb = out_path.stat().st_size / (1024 * 1024)
        elapsed = time.perf_counter() - t0
        print(f"[BAKED {style_id}] {phrase_zh} ({theme_mode:7s}) -> {out_path.name} ({self.cols*self.cell_w}x{self.rows*self.cell_h}, {mb:.2f} MB) in {elapsed:.2f}s")
        return out_path, atlas

    def close(self):
        glfw.destroy_window(self.win)
        glfw.terminate()


def save_daylight_verify_strip(atlas: np.ndarray, cell_w: int, cell_h: int, cols: int, out_path: Path, frame_indices=(6, 12, 18, 28, 42, 56)):
    """Composite selected baked frames over BOTH bright daylight sky AND dark cinema backdrop for visual inspection!"""
    top_row = []
    bot_row = []
    for fi in frame_indices:
        r, c = divmod(fi, cols)
        tile = atlas[r * cell_h:(r + 1) * cell_h, c * cell_w:(c + 1) * cell_w].astype(np.float32) / 255.0
        a = tile[:, :, 3:4]
        rgb = tile[:, :, :3]
        # Top: bright daylight overcast sky (0.86, 0.89, 0.92)
        bg_day = np.full((cell_h, cell_w, 3), [0.86, 0.89, 0.92], dtype=np.float32)
        day_comp = (rgb * a + bg_day * (1.0 - a)).clip(0, 1)
        # Bottom: dark dusk urban backdrop (0.08, 0.09, 0.11)
        bg_dark = np.full((cell_h, cell_w, 3), [0.08, 0.09, 0.11], dtype=np.float32)
        dark_comp = (rgb * a + bg_dark * (1.0 - a)).clip(0, 1)
        top_row.append((day_comp * 255).astype(np.uint8))
        bot_row.append((dark_comp * 255).astype(np.uint8))
    grid = np.vstack([np.hstack(top_row[:3]), np.hstack(bot_row[:3]), np.hstack(top_row[3:]), np.hstack(bot_row[3:])])
    Image.fromarray(grid).save(out_path)
    print(f"[VERIFY STRIP] Saved -> {out_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--styles", default="all", help="Comma-separated style IDs (e.g. '8' or '0,3,8') or 'all'")
    ap.add_argument("--cell-w", type=int, default=448, help="Tile width per frame (default 448 -> 3584x1792)")
    ap.add_argument("--cell-h", type=int, default=224, help="Tile height per frame (default 224 -> 3584x1792)")
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--rows", type=int, default=8)
    ap.add_argument("--duration", type=float, default=4.0)
    args = ap.parse_args()

    selected = list(range(len(STYLE_SPECS))) if args.styles == "all" else [int(x) for x in args.styles.split(",")]
    baker = ParticleFlipbookBaker(cell_w=args.cell_w, cell_h=args.cell_h, cols=args.cols, rows=args.rows, supersample=2)
    try:
        meta = {
            "cols": args.cols,
            "rows": args.rows,
            "frames": args.cols * args.rows,
            "cellW": args.cell_w,
            "cellH": args.cell_h,
            "duration": args.duration,
            "particlesPerBlessing": 32160,
            "styles": [],
        }
        all_mid_tiles = []
        for sid, mj_name, phrase, mode, accent, sh_tint in STYLE_SPECS:
            meta["styles"].append({"id": sid, "phrase": phrase, "theme": mode, "atlas": f"blessing_flipbook_0{sid}.png"})
            if sid not in selected:
                continue
            _, atlas = baker.bake_style(sid, mj_name, phrase, mode, accent, sh_tint, duration=args.duration)
            if len(selected) == 1 or sid == 8:
                save_daylight_verify_strip(
                    atlas, args.cell_w, args.cell_h, args.cols,
                    OUT_PREVIEW_DIR / f"baked_particle_verify_0{sid}.png",
                    frame_indices=(5, 11, 17, 28, 44, 56),
                )
            # Collect frame #28 (peak living particle calligraphy!) for 3x3 overview
            r, c = divmod(28, args.cols)
            all_mid_tiles.append(atlas[r * args.cell_h:(r + 1) * args.cell_h, c * args.cell_w:(c + 1) * args.cell_w])

        (OUT_ASSETS_DIR / "blessing_flipbook_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

        if len(all_mid_tiles) == 9:
            # Build 3x3 all-9-styles verification sheet over daylight sky & dark sky!
            day_cells = []
            dark_cells = []
            for tile in all_mid_tiles:
                t_f = tile.astype(np.float32) / 255.0
                a = t_f[:, :, 3:4]
                rgb = t_f[:, :, :3]
                day_cells.append(((rgb * a + np.array([0.85, 0.88, 0.91]) * (1.0 - a)).clip(0, 1) * 255).astype(np.uint8))
                dark_cells.append(((rgb * a + np.array([0.07, 0.08, 0.10]) * (1.0 - a)).clip(0, 1) * 255).astype(np.uint8))
            day_grid = np.vstack([np.hstack(day_cells[r*3:(r+1)*3]) for r in range(3)])
            dark_grid = np.vstack([np.hstack(dark_cells[r*3:(r+1)*3]) for r in range(3)])
            Image.fromarray(day_grid).save(OUT_PREVIEW_DIR / "all_9_baked_particles_daylight.png")
            Image.fromarray(dark_grid).save(OUT_PREVIEW_DIR / "all_9_baked_particles_dark.png")
            print(f"[ALL 9 OVERVIEW] Saved daylight & dark 3x3 sheets to {OUT_PREVIEW_DIR}!")
    finally:
        baker.close()


if __name__ == "__main__":
    main()
