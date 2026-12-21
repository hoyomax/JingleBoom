"""
End-to-end 10-second street walking video test:
1. Cuts exact 10.0s segment (1280x720 @ 30fps) from chosen YouTube street clip.
2. Tracks the walking pedestrian's real 3D head pose per frame with MediaPipe FaceLandmarker.
3. Feeds real per-frame 3D head poses + simulated MR hand pinch/release + eye-gaze lock
   into our EXACT production C++17 480 Hz physics engine (sim_cli.exe / native/sim_world.h).
4. Invokes Blender 5.2 to render the actual 2,997-tri 2K 12-bone SantaHat_Rigged.blend
   and composites onto the 10s street clip with ffmpeg.
5. Generates quantitative tracking metrics + a 3x4 keyframe contact sheet for visual QA.
"""

import json
import math
import subprocess
import sys
from pathlib import Path
import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
import numpy as np

PROJECT_ROOT = Path(r"T:\PICO\圣诞")
QA_DIR = PROJECT_ROOT / "QA" / "StreetHatTest"
MODEL_PATH = QA_DIR / "face_landmarker.task"
SIM_CLI = QA_DIR / "sim_cli.exe"
BLENDER = Path(r"T:\Blender 5.2\blender.exe")
FFMPEG = Path(r"C:\Program Files\DownloadHelper CoApp\ffmpeg.exe")

HFOV_DEG = 46.0       # Matches ~46mm street cinema/DSLR lens (eliminates wide-angle brim distortion!)
EYE_Y = 1.55
FACE_WIDTH_M = 0.148  # adult temple-to-temple width in meters
FACE_HEIGHT_M = 0.190 # adult hairline-to-chin height in meters
INPUT_SIZE = 128
OUTPUT_SIZE = 608
HAT_COUNT = 6


def mat3_to_quat_xyzw(R: np.ndarray):
    """Convert 3x3 proper rotation matrix to unit quaternion (x, y, z, w)."""
    # Orthonormalize via SVD to guard against scale/numerical drift
    U, _, Vt = np.linalg.svd(R)
    M = U @ Vt
    if np.linalg.det(M) < 0:
        U[:, -1] *= -1
        M = U @ Vt
    tr = M[0, 0] + M[1, 1] + M[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2.0
        w = 0.25 * s
        x = (M[2, 1] - M[1, 2]) / s
        y = (M[0, 2] - M[2, 0]) / s
        z = (M[1, 0] - M[0, 1]) / s
    elif M[0, 0] > M[1, 1] and M[0, 0] > M[2, 2]:
        s = math.sqrt(1.0 + M[0, 0] - M[1, 1] - M[2, 2]) * 2.0
        w = (M[2, 1] - M[1, 2]) / s
        x = 0.25 * s
        y = (M[0, 1] + M[1, 0]) / s
        z = (M[0, 2] + M[2, 0]) / s
    elif M[1, 1] > M[2, 2]:
        s = math.sqrt(1.0 + M[1, 1] - M[0, 0] - M[2, 2]) * 2.0
        w = (M[0, 2] - M[2, 0]) / s
        x = (M[0, 1] + M[1, 0]) / s
        y = 0.25 * s
        z = (M[1, 2] + M[2, 1]) / s
    else:
        s = math.sqrt(1.0 + M[2, 2] - M[0, 0] - M[1, 1]) * 2.0
        w = (M[1, 0] - M[0, 1]) / s
        x = (M[0, 2] + M[2, 0]) / s
        y = (M[1, 2] + M[2, 1]) / s
        z = 0.25 * s
    n = math.sqrt(x * x + y * y + z * z + w * w)
    return (x / n, y / n, z / n, w / n)


def project_stage_to_px(pos, w, h, fx, fy, cx, cy):
    depth = -pos[2]
    if depth <= 0.05:
        return None
    u = cx + fx * (pos[0] / depth)
    v = cy - fy * ((pos[1] - EYE_Y) / depth)
    return (u, v)


def run_pipeline(
    src_video: Path,
    start_sec: float,
    duration_sec: float = 10.0,
    pinch_sec: float = 1.0,
    release_sec: float = 2.2,
    out_prefix: str = "street_hat_test_10s",
    calib_frames: list[int] | None = None,
):
    clip_10s = QA_DIR / f"{out_prefix}_src.mp4"
    print(f"[1/5] Cutting {duration_sec:.1f}s clip from {src_video.name} @ {start_sec:.2f}s -> {clip_10s.name}")
    subprocess.run(
        [
            str(FFMPEG), "-y",
            "-ss", f"{start_sec:.3f}",
            "-i", str(src_video),
            "-t", f"{duration_sec:.3f}",
            "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=30",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-an",
            str(clip_10s),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    cap = cv2.VideoCapture(str(clip_10s))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    dt = 1.0 / fps
    fx = (w * 0.5) / math.tan(math.radians(HFOV_DEG * 0.5))
    fy = fx
    cx, cy = w * 0.5, h * 0.5

    print(f"[2/5] Tracking real pedestrian 3D head pose with MediaPipe FaceLandmarker ({w}x{h} @ {fps:.2f}fps)...")
    base_options = mp_python.BaseOptions(model_asset_buffer=MODEL_PATH.read_bytes())
    options = mp_vision.FaceLandmarkerOptions(
        base_options=base_options,
        running_mode=mp_vision.RunningMode.VIDEO,
        num_faces=4,
        min_face_detection_confidence=0.45,
        min_face_presence_confidence=0.52,
        min_tracking_confidence=0.52,
        output_facial_transformation_matrixes=True,
    )
    detector = mp_vision.FaceLandmarker.create_from_options(options)

    raw_frames = []
    tracked_states = []
    prev_anchor_uv = None
    smooth_depth = None
    missed_streak = 0

    fi = 0
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        raw_frames.append(bgr)
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        ts_ms = int(round(fi * 1000.0 / fps))
        res = detector.detect_for_video(mp_img, ts_ms)

        # Pick the primary tracked pedestrian (continuous nearest-neighbor to previous face, or largest face initially)
        chosen_idx = -1
        if res.face_landmarks:
            if prev_anchor_uv is None:
                best_area = -1.0
                for idx_f, lms in enumerate(res.face_landmarks):
                    xs = [p.x for p in lms]; ys = [p.y for p in lms]
                    area = (max(xs) - min(xs)) * (max(ys) - min(ys))
                    if area > best_area:
                        best_area = area
                        chosen_idx = idx_f
            else:
                best_dist = 0.22
                for idx_f, lms in enumerate(res.face_landmarks):
                    u = lms[10].x; v = lms[10].y
                    d = math.hypot(u - prev_anchor_uv[0], v - prev_anchor_uv[1])
                    if d < best_dist:
                        best_dist = d
                        chosen_idx = idx_f

        if chosen_idx >= 0:
            lms = res.face_landmarks[chosen_idx]
            prev_anchor_uv = (lms[10].x, lms[10].y)
            missed_streak = 0

            # Landmarks: temples (#234, #454), forehead hairline (#10), brow center (#9), chin (#152), eyes (#33, #263)
            p_l = np.array([lms[234].x * w, lms[234].y * h])
            p_r = np.array([lms[454].x * w, lms[454].y * h])
            p_forehead = np.array([lms[10].x * w, lms[10].y * h])
            p_chin = np.array([lms[152].x * w, lms[152].y * h])
            eye_top_y = min(lms[33].y, lms[263].y)

            # Extract 3D rotation matrix from MediaPipe facial transformation matrix
            if res.facial_transformation_matrixes and chosen_idx < len(res.facial_transformation_matrixes):
                M4 = np.asarray(res.facial_transformation_matrixes[chosen_idx], dtype=np.float64)
                R = M4[:3, :3].copy()
                for col in range(3):
                    n = np.linalg.norm(R[:, col])
                    if n > 1e-6:
                        R[:, col] /= n
            else:
                R = np.eye(3, dtype=np.float64)

            # Un-foreshorten temple width by cos(yaw) so side profile turns keep exact physical depth & scale!
            cos_yaw = max(abs(float(R[0, 0])), 0.56)
            face_w_px = float(np.linalg.norm(p_r - p_l))
            face_w_unyaw = face_w_px / cos_yaw
            face_h_px = float(np.linalg.norm(p_forehead - p_chin))

            # Strict forehead/eye in-frame & collapse check:
            # Prevents MediaPipe from clamping forehead #10 onto the neck/chin when head exits the top border!
            forehead_inside = (0.035 * w <= p_forehead[0] <= 0.965 * w) and (0.042 * h <= p_forehead[1] <= 0.95 * h)
            eyes_inside = (0.078 <= eye_top_y <= 0.94)
            aspect_ok = (face_h_px / max(face_w_unyaw, 12.0)) >= 0.86

            if not (forehead_inside and eyes_inside and aspect_ok):
                # Head/forehead is exiting the frame -> IMMEDIATELY mark valid=True, in_frame=False
                # so sim_world.h coasts the hat OFF-SCREEN along head exit velocity & hides in <1 frame!
                missed_streak += 1
                tracked_states.append({
                    "valid": True,
                    "in_frame": False,
                    "pos": tracked_states[-1]["pos"] if tracked_states else [0.0, 0.0, -2.0],
                    "quat": tracked_states[-1]["quat"] if tracked_states else [0.0, 0.0, 0.0, 1.0],
                    "scale": tracked_states[-1]["scale"] if tracked_states else 0.93,
                    "confidence": 0.0,
                    "crown_uv": None,
                    "target_uv": None,
                    "face_h_px": 0.0,
                })
                fi += 1
                continue

            depth_w = fx * FACE_WIDTH_M / max(face_w_unyaw, 16.0)
            depth_h = fy * FACE_HEIGHT_M / max(face_h_px, 20.0)
            raw_depth = depth_w * 0.35 + depth_h * 0.65
            raw_depth = float(np.clip(raw_depth, 0.70, 6.5))
            if smooth_depth is None:
                smooth_depth = raw_depth
            else:
                # Responsive depth filter so rapid walking toward/away keeps exact perspective size!
                smooth_depth = smooth_depth * 0.52 + raw_depth * 0.48

            # Upper forehead hairline anchor: front brim rests right along the hairline (never over eyes!)
            crown_uv = p_forehead.copy()

            # Back-project forehead surface at smooth_depth into Stage space (+X right, +Y up, -Z forward)
            sx = ((crown_uv[0] - cx) / fx) * smooth_depth
            sy = EYE_Y - ((crown_uv[1] - cy) / fy) * smooth_depth
            sz = -smooth_depth

            # Anatomical shift back into TRUE adult oval skull center (~11.0cm behind forehead skin surface #10)
            # and seated -2.2cm down along -head_up. With the oval back-cupped Santa hat geometry,
            # the front brim sits flush on the forehead hairline while the back brim & red dome wrap
            # 100% over the occiput & parietal hair with ZERO exposed back hair in side profile!
            head_fwd = R[:, 2]  # points outward from face toward camera (+Z_stage)
            head_up = R[:, 1]
            pos_3d = np.array([sx, sy, sz], dtype=np.float64) - head_fwd * 0.110 - head_up * 0.022

            # Balanced subtle forward brow alignment (+4.5 deg): eliminates front temples sliver
            # while the oval cupped back brim & dome keep 100% of back hair covered in side profile!
            pitch_rad = math.radians(+4.5)
            cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
            R_wear = R @ np.array([[1.0, 0.0, 0.0], [0.0, cp, -sp], [0.0, sp, cp]], dtype=np.float64)

            q_xyzw = mat3_to_quat_xyzw(R_wear)
            target_proj = project_stage_to_px(pos_3d, w, h, fx, fy, cx, cy)
            in_frame = (
                target_proj is not None
                and (0.025 * w <= target_proj[0] <= 0.975 * w)
                and (0.025 * h <= target_proj[1] <= 0.96 * h)
            )

            tracked_states.append({
                "valid": True,
                "in_frame": bool(in_frame),
                "pos": [float(pos_3d[0]), float(pos_3d[1]), float(pos_3d[2])],
                "quat": [float(v) for v in q_xyzw],
                "scale": 0.97,  # snug oval adult wrap (flush temples + full occipital hair coverage)
                "confidence": 0.96,
                "crown_uv": [float(crown_uv[0]), float(crown_uv[1])],
                "target_uv": [float(target_proj[0]), float(target_proj[1])] if target_proj else None,
                "face_h_px": float(face_h_px),
            })
        else:
            missed_streak += 1
            # Do NOT fabricate fake poses or linger when person leaves frame! Report out-of-frame honestly.
            tracked_states.append({
                "valid": False,
                "in_frame": False,
                "pos": [0.0, 0.0, -2.0],
                "quat": [0.0, 0.0, 0.0, 1.0],
                "scale": 1.0,
                "confidence": 0.0,
                "crown_uv": None,
                "target_uv": None,
                "face_h_px": 0.0,
            })
        fi += 1

    cap.release()
    detector.close()
    n_frames = len(raw_frames)
    detected_frames = sum(1 for s in tracked_states if s["in_frame"])
    print(f"  Tracked {detected_frames}/{n_frames} frames ({100.0*detected_frames/max(1,n_frames):.1f}%)")

    # [3/5] Build input trace for our EXACT production C++17 480 Hz physics engine (sim_cli.exe)!
    print("[3/5] Running production C++17 480 Hz 12-bone physics engine (sim_cli.exe)...")
    sim_in_lines = []
    frame_meta = []

    # Position player eye anchor slightly forward (-0.42m) so the 3 auto-replenishing floating hats
    # sit cleanly along the lower foreground edge at 46-deg street camera FOV without obstructing the pedestrian
    sim_head_y = EYE_Y + 0.01
    sim_head_z = -0.42
    # Pinch target is the upper crown of the center floating hat (so it hangs under gravity from two fingers!)
    hat1_center = np.array([0.0, sim_head_y - 0.25 + 0.14, sim_head_z - 0.58], dtype=np.float64)

    for fi in range(n_frames):
        t = fi * dt
        st = tracked_states[fi]
        buf = [0.0] * INPUT_SIZE
        # Player head anchor for floating hand-tray framing
        buf[72] = 0.0; buf[73] = sim_head_y; buf[74] = sim_head_z
        buf[75] = 0.0; buf[76] = -1.0
        buf[78] = 80.0
        buf[80] = 0.0

        # Eye gaze tracks the walking pedestrian's head silently (no visual ring!)
        if st["valid"]:
            base = 88
            buf[base + 0] = 1.0
            buf[base + 1] = 1.0 if st["in_frame"] else 0.0
            buf[base + 2] = st["pos"][0]
            buf[base + 3] = st["pos"][1]
            buf[base + 4] = st["pos"][2]
            buf[base + 5] = st["quat"][0]
            buf[base + 6] = st["quat"][1]
            buf[base + 7] = st["quat"][2]
            buf[base + 8] = st["quat"][3]
            buf[base + 9] = st["scale"]
            buf[base + 10] = st["confidence"]
            if st["in_frame"]:
                tp = np.array(st["pos"], dtype=np.float64)
                gdir = tp - np.array([0.0, sim_head_y, sim_head_z])
                gnorm = max(float(np.linalg.norm(gdir)), 1e-5)
                gdir /= gnorm
                buf[81] = 0.0; buf[82] = sim_head_y; buf[83] = sim_head_z
                buf[84] = float(gdir[0]); buf[85] = float(gdir[1]); buf[86] = float(gdir[2])
                buf[87] = 1.0

        # Simulated MR Right Hand interaction:
        # Approach -> pinch center hat -> lift & sway -> release to launch onto pedestrian's head
        approach_start = max(0.10, pinch_sec - 0.30)
        pinch_pos_meta = None
        if approach_start <= t <= release_sec + 0.35:
            rh = 36
            buf[rh + 0] = 1.0  # valid right hand
            if t < pinch_sec:
                u = (t - approach_start) / max(0.05, pinch_sec - approach_start)
                pos = hat1_center + np.array([0.14 * (1.0 - u), -0.06 * (1.0 - u), 0.06 * (1.0 - u)])
                gap = 0.085 - 0.030 * u  # open fingers approaching
            elif t < release_sec:
                u = (t - pinch_sec) / (release_sec - pinch_sec)
                # Lift & perform an expressive two-finger sway to showcase gravity-hang pendulum & soft-cloth sag!
                sway_x = 0.135 * math.sin(u * math.pi * 2.2)
                lift_y = 0.095 * math.sin(u * math.pi)
                pos = hat1_center + np.array([sway_x, lift_y, 0.03 * math.sin(u * math.pi)])
                gap = 0.016  # tight two-finger pinch (< 4.4cm) -> triggers gravity-hang pendulum!
                pinch_pos_meta = [float(pos[0]), float(pos[1]), float(pos[2])]
            else:
                pos = hat1_center + np.array([0.03, 0.06, -0.02])
                gap = 0.095  # open fingers (> 6.8cm) -> launches hat with Disney magic trail!

            # Thumb tip & index tip
            buf[rh + 1] = float(pos[0] - gap * 0.5)
            buf[rh + 2] = float(pos[1])
            buf[rh + 3] = float(pos[2])
            buf[rh + 4] = float(pos[0] + gap * 0.5)
            buf[rh + 5] = float(pos[1])
            buf[rh + 6] = float(pos[2])
            # Palm quat (slight roll during sway)
            roll = 0.25 * math.sin(max(0.0, t - pinch_sec) * 5.0) if pinch_sec <= t < release_sec else 0.0
            buf[rh + 10] = 0.0; buf[rh + 11] = 0.0; buf[rh + 12] = math.sin(roll * 0.5); buf[rh + 13] = math.cos(roll * 0.5)
            buf[rh + 14] = float(pos[0]); buf[rh + 15] = float(pos[1] - 0.04); buf[rh + 16] = float(pos[2] + 0.03)
            buf[rh + 17] = 1.0

        sim_in_lines.append(f"{dt:.6f} " + " ".join(f"{v:.6f}" for v in buf))
        frame_meta.append({
            "frame": fi,
            "t": round(t, 4),
            "target": st if st["valid"] else None,
            "pinch_pos": pinch_pos_meta,
        })

    (QA_DIR / "sim_in.txt").write_text("\n".join(sim_in_lines) + "\n", encoding="utf-8")
    (QA_DIR / "test_meta.json").write_text(json.dumps({
        "source_video": str(src_video),
        "start_sec": start_sec,
        "width": w,
        "height": h,
        "fps": fps,
        "hfov_deg": HFOV_DEG,
        "eye_y": EYE_Y,
        "pinch_sec": pinch_sec,
        "release_sec": release_sec,
        "frames": frame_meta,
    }), encoding="utf-8")

    subprocess.run([str(SIM_CLI), str(QA_DIR / "sim_in.txt"), str(QA_DIR / "sim_out.txt")], check=True)

    # Parse sim_out.txt and compute quantitative tracking & stability metrics
    sim_outs = [
        [float(v) for v in ln.split()]
        for ln in (QA_DIR / "sim_out.txt").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]

    hat1_base = 32 + 1 * 96
    grab_frame = launch_frame = land_frame = None
    worn_errors_px = []
    worn_hat_uvs = []
    out_of_frame_hidden_count = 0
    out_of_frame_total_count = 0

    for fi, out in enumerate(sim_outs):
        st_hat = int(round(out[hat1_base + 0]))
        vis = out[hat1_base + 1] > 0.5
        if grab_frame is None and st_hat == 1:
            grab_frame = fi
        if launch_frame is None and st_hat == 2:
            launch_frame = fi
        if land_frame is None and st_hat == 3:
            land_frame = fi

        tinfo = tracked_states[fi]
        if st_hat == 3:
            if not tinfo["in_frame"]:
                out_of_frame_total_count += 1
                if not vis:
                    out_of_frame_hidden_count += 1
            elif vis and tinfo.get("target_uv") is not None:
                hat_pos = [out[hat1_base + 3], out[hat1_base + 4], out[hat1_base + 5]]
                proj = project_stage_to_px(hat_pos, w, h, fx, fy, cx, cy)
                if proj is not None:
                    # Compare projected hat root against the exact 3D skull-center head anchor
                    tuv = tinfo["target_uv"]
                    err = math.hypot(proj[0] - tuv[0], proj[1] - tuv[1])
                    worn_errors_px.append(err)
                    worn_hat_uvs.append(proj)

    # Compute high-frequency residual jitter (2nd-order difference of hat screen position)
    jitters = []
    for k in range(1, len(worn_hat_uvs) - 1):
        p0, p1, p2 = worn_hat_uvs[k - 1], worn_hat_uvs[k], worn_hat_uvs[k + 1]
        j = math.hypot(p1[0] - 0.5 * (p0[0] + p2[0]), p1[1] - 0.5 * (p0[1] + p2[1]))
        jitters.append(j)

    metrics = {
        "source_video": src_video.name,
        "frames": n_frames,
        "fps": fps,
        "pedestrian_detected_frames": detected_frames,
        "detection_rate_pct": round(100.0 * detected_frames / max(1, n_frames), 1),
        "grab_time_s": round(grab_frame * dt, 2) if grab_frame is not None else None,
        "launch_time_s": round(launch_frame * dt, 2) if launch_frame is not None else None,
        "land_time_s": round(land_frame * dt, 2) if land_frame is not None else None,
        "flight_duration_s": round((land_frame - launch_frame) * dt, 2) if (land_frame and launch_frame) else None,
        "worn_tracked_frames": len(worn_errors_px),
        "mean_head_align_err_px": round(float(np.mean(worn_errors_px)), 2) if worn_errors_px else None,
        "p95_head_align_err_px": round(float(np.percentile(worn_errors_px, 95)), 2) if worn_errors_px else None,
        "mean_jitter_px": round(float(np.mean(jitters)), 2) if jitters else None,
        "out_of_frame_frames": out_of_frame_total_count,
        "out_of_frame_hidden_frames": out_of_frame_hidden_count,
    }
    metrics_path = QA_DIR / (f"{out_prefix}_metrics.json" if out_prefix != "street_hat_test_10s" else "tracking_metrics.json")
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    print("TRACKING METRICS:")
    print(json.dumps(metrics, indent=2, ensure_ascii=False))

    # [4/5] Render actual rigged SantaHat_Rigged.blend in Blender 5.2 EEVEE
    blender_cmd = [str(BLENDER), "--factory-startup", "--background", "--python", str(QA_DIR / "render_street_hat.py")]
    if calib_frames:
        blender_cmd += ["--", "--frames", ",".join(str(x) for x in calib_frames)]
        print(f"[4/5] Fast calibration render of {len(calib_frames)} keyframes in Blender 5.2...")
        subprocess.run(blender_cmd, check=True)
        # Composite only those keyframes into a 2x3 calibration inspection sheet!
        tiles = []
        state_labels = {0: "FLOAT", 1: "PINCH+DEFORM", 2: "FLYING", 3: "WORN"}
        for idx_s in calib_frames:
            bg = raw_frames[min(idx_s, len(raw_frames) - 1)].copy()
            rgba_path = QA_DIR / "hat_rgba" / f"hat_{idx_s:04d}.png"
            fg = cv2.imdecode(np.fromfile(str(rgba_path), dtype=np.uint8), cv2.IMREAD_UNCHANGED)
            if fg is not None and fg.shape[2] == 4:
                fg_bgr = fg[:, :, :3].astype(np.float32)
                a = fg[:, :, 3:4].astype(np.float32) / 255.0
                comp_f = fg_bgr * a + bg.astype(np.float32) * (1.0 - a)
                bright = np.clip((fg_bgr - 228.0) / 27.0, 0.0, 1.0) * a
                if float(bright.max()) > 0.02:
                    glow_src = fg_bgr * bright
                    g1 = cv2.GaussianBlur(glow_src, (0, 0), sigmaX=5.0, sigmaY=5.0)
                    g2 = cv2.GaussianBlur(glow_src, (0, 0), sigmaX=16.0, sigmaY=16.0)
                    comp_f = np.clip(comp_f + g1 * 0.85 + g2 * 0.55, 0.0, 255.0)
                comp = comp_f.astype(np.uint8)
            else:
                comp = bg
            out = sim_outs[min(idx_s, len(sim_outs) - 1)]
            st_hat = int(round(out[hat1_base + 0]))
            vis = out[hat1_base + 1] > 0.5
            tag = f"f={idx_s} t={idx_s*dt:.2f}s | {state_labels.get(st_hat, '?')}" + ("" if vis else " (HIDDEN)")
            small = cv2.resize(comp, (640, 360), interpolation=cv2.INTER_AREA)
            cv2.rectangle(small, (0, 0), (640, 30), (18, 20, 26), -1)
            cv2.putText(small, tag, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 240, 170), 1, cv2.LINE_AA)
            tiles.append(small)
        cols = 3
        while len(tiles) % cols != 0:
            tiles.append(np.zeros_like(tiles[0]))
        rows = [np.hstack(tiles[r * cols : (r + 1) * cols]) for r in range(len(tiles) // cols)]
        sheet = np.vstack(rows)
        calib_path = QA_DIR / f"{out_prefix}_calib.png"
        ok_enc, enc_buf = cv2.imencode(".png", sheet)
        if ok_enc:
            enc_buf.tofile(str(calib_path))
            print(f"Saved calibration check sheet -> {calib_path}")
        return

    print(f"[4/5] Rendering {n_frames} RGBA frames of rigged 2,997-tri 2K 12-bone Santa hats in Blender 5.2...")
    subprocess.run(blender_cmd, check=True)

    # [5/5] Composite RGBA hat renders + Disney optical pixie-dust bloom onto real street video!
    final_mp4 = QA_DIR / f"{out_prefix}.mp4"
    print(f"[5/5] Compositing final verification video with Disney magic bloom -> {final_mp4}")
    # First composite with soft additive glow on the ultra-bright emissive Disney star/ribbon pixels
    rgba_dir = QA_DIR / "hat_rgba"
    comp_dir = QA_DIR / "comp_rgb"
    comp_dir.mkdir(parents=True, exist_ok=True)
    for old in comp_dir.glob("*.png"):
        old.unlink()

    for fi in range(n_frames):
        bg = raw_frames[fi].astype(np.float32)
        fg = cv2.imdecode(np.fromfile(str(rgba_dir / f"hat_{fi:04d}.png"), dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        if fg is not None and fg.shape[2] == 4:
            fg_bgr = fg[:, :, :3].astype(np.float32)
            a = fg[:, :, 3:4].astype(np.float32) / 255.0
            comp = fg_bgr * a + bg * (1.0 - a)
            # Extract luminous emissive Disney star/ribbon pixels (max channel > 235) for warm golden/pastel bloom!
            max_ch = np.max(fg_bgr, axis=2, keepdims=True)
            bright = np.clip((max_ch - 234.0) / 21.0, 0.0, 1.0) * a
            if float(bright.max()) > 0.02:
                glow_src = fg_bgr * bright
                glow1 = cv2.GaussianBlur(glow_src, (0, 0), sigmaX=6.0, sigmaY=6.0)
                glow2 = cv2.GaussianBlur(glow_src, (0, 0), sigmaX=18.0, sigmaY=18.0)
                comp = np.clip(comp + glow1 * 0.90 + glow2 * 0.60, 0.0, 255.0)
            out_u8 = comp.astype(np.uint8)
        else:
            out_u8 = raw_frames[fi]
        ok_e, buf_e = cv2.imencode(".jpg", out_u8, [cv2.IMWRITE_JPEG_QUALITY, 96])
        if ok_e:
            buf_e.tofile(str(comp_dir / f"comp_{fi:04d}.jpg"))

    subprocess.run(
        [
            str(FFMPEG), "-y",
            "-framerate", f"{fps:.6f}",
            "-i", str(comp_dir / "comp_%04d.jpg"),
            "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(final_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Generate 3x4 annotated contact sheet (12 key moments across the 10s video) for visual QA!
    cap2 = cv2.VideoCapture(str(final_mp4))
    sample_indices = np.linspace(0, n_frames - 1, 12, dtype=int).tolist()
    # Ensure grab, mid-flight, landing, and end moments are explicitly featured
    if grab_frame and launch_frame and land_frame:
        rem = max(1, (n_frames - 1) - land_frame)
        sample_indices = [
            min(5, n_frames - 1),
            min(n_frames - 1, grab_frame + 5),
            min(n_frames - 1, max(grab_frame + 8, (grab_frame + launch_frame) // 2)),
            min(n_frames - 1, launch_frame + 3),
            min(n_frames - 1, (launch_frame + land_frame) // 2),
            min(n_frames - 1, land_frame + 2),
            min(n_frames - 1, land_frame + int(rem * 0.16)),
            min(n_frames - 1, land_frame + int(rem * 0.34)),
            min(n_frames - 1, land_frame + int(rem * 0.52)),
            min(n_frames - 1, land_frame + int(rem * 0.70)),
            min(n_frames - 1, land_frame + int(rem * 0.86)),
            n_frames - 3,
        ]
    tiles = []
    state_labels = {0: "FLOAT", 1: "PINCH+DEFORM", 2: "FLYING", 3: "WORN"}
    for idx_s in sample_indices:
        cap2.set(cv2.CAP_PROP_POS_FRAMES, idx_s)
        ok, img = cap2.read()
        if not ok:
            continue
        out = sim_outs[min(idx_s, len(sim_outs) - 1)]
        st_hat = int(round(out[hat1_base + 0]))
        vis = out[hat1_base + 1] > 0.5
        tag = f"t={idx_s*dt:.2f}s | {state_labels.get(st_hat, '?')}" + ("" if vis else " (OUT-OF-FRAME HIDDEN)")
        small = cv2.resize(img, (480, 270), interpolation=cv2.INTER_AREA)
        cv2.rectangle(small, (0, 0), (480, 28), (18, 20, 26), -1)
        cv2.putText(small, tag, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (255, 240, 170), 1, cv2.LINE_AA)
        tiles.append(small)
    cap2.release()

    if len(tiles) == 12:
        rows = [np.hstack(tiles[r * 4 : (r + 1) * 4]) for r in range(3)]
        sheet = np.vstack(rows)
        sheet_name = "street_hat_contact_sheet.png" if out_prefix == "street_hat_test_10s" else f"{out_prefix}_contact_sheet.png"
        sheet_path = QA_DIR / sheet_name
        ok_enc, enc_buf = cv2.imencode(".png", sheet)
        if ok_enc:
            enc_buf.tofile(str(sheet_path))
            print(f"Saved 3x4 keyframe contact sheet -> {sheet_path}")

    print(f"DONE! Video: {final_mp4} ({final_mp4.stat().st_size} bytes)")


if __name__ == "__main__":
    src = Path(sys.argv[1])
    start = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    dur = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
    pinch = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
    rel = float(sys.argv[5]) if len(sys.argv) > 5 else 2.2
    prefix = sys.argv[6] if len(sys.argv) > 6 else "street_hat_test_10s"
    calib = [int(x) for x in sys.argv[7].split(",") if x.strip()] if len(sys.argv) > 7 and sys.argv[7] else None
    run_pipeline(src, start, dur, pinch, rel, prefix, calib)
