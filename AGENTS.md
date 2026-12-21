# JingleBoom — Project Agent Guide (`AGENTS.md`)

## Project Overview

`JingleBoom` (`com.hoyomax.xmasspace`, display name `圣诞礼炮`) is a PICO Space Pro MR game built with the exact same engine and toolchain as `T:\PICO\airhoops\Source`:

- **Engine / SDK**: PICO Spatial SDK `6.3.4` (`com.pico.spatial:bom:6.3.4`), Kotlin `2.1.20`, Compose Compiler `2.1.20`, AGP `8.13.2`, Gradle `8.13`, Android SDK `35` (`arm64-v8a` only)
- **Native Core**: ARM64 C++17 480 Hz 3-hat 12-bone soft-body simulation (`native/sim_world.h`, `native/sim_bridge.cpp`) built with NDK `27.2.12479018` into `app/src/main/jniLibs/arm64-v8a/libxmas_sim.so` (`-Wl,-z,max-page-size=16384`)
- **Rigged Hero Asset**: `app/src/main/assets/santa_hat.glb` extracted from `T:\HOYOMAX UE5\1218\圣诞\Flight\Rig\GoblinFlight.blend` (`SK_Hat`), optimized to **2,997 tris**, **2K (2048×2048) PBR textures**, and a **12-bone skeleton** (`hat_root`, 4 brim flex bones, 7 crown/tail/pom-pom chain bones) driven via `SkeletonPoseComponent` at `AnimationEvents.PostSystemUpdate`
- **Container**: `DefaultStage` (Mixed passthrough `pico.spatial.stage.style = 1`) + `SpatialView` + pure SpatialUI `AttachmentPanel` (`PicoTheme`, zero Material/Material3)

## Hard Rules

1. **SpatialUI Only**: All 2D UI must use `com.pico.spatial.ui.design.*` + `PicoTheme`. Never add or import Material/Material3. Preserve Compose exclusions in `app/build.gradle.kts`.
2. **16 KiB Page Size**: Every `.so` must pass `QA/CheckPageSize.ps1` and `zipalign -c -P 16 4`.
3. **Entity Naming & Skeleton Updates**: Never use hyphens in `Entity.setName(...)`. Attach `SkeletonPoseComponent` only to `findSkinnedMeshEntity().firstOrNull()` and flush per-frame procedural poses in `AnimationEvents.PostSystemUpdate`.
4. **Native ABI Sync**: Keep `native/sim_world.h` and `SimFrame.kt` indices synchronized (`INPUT_SIZE = 128`, `OUTPUT_SIZE = 664`, `TRAY_SLOTS = 3`, `HAT_COUNT = 6`, `COLOR_COUNT = 6`, `STYLE_COUNT = 9`, `BONE_COUNT = 12`, `SNOWBALL_COUNT = 4`). Rebuild `.so` via `.\Build.ps1` after any C++ change.
5. **SpatialML Privacy Boundary**: Reading 3D person/face head poses back into app memory requires `android.permission.CAMERA` runtime consent (already declared in `AndroidManifest.xml`).

## Build & Verification

```powershell
.\Build.ps1 -Offline          # Native C++17 .so + Release APK + JUnit + Lint + 16 KiB QA
.\Build.ps1 -DebugBuild       # Debug APK + JUnit + QA
.\Build.ps1 -Check            # Re-verify Builds\JingleBoom.apk
.\Build.ps1 -Install -Launch  # Install & launch on connected PICO Space Pro
```

## Next Steps

1. Connect a PICO Space Pro headset and attach a live SpatialML `HeadPerceptionSource` (MediaPipe FaceLandmarker / multi-face detector + exposure-time `StageRegistration`) to `HeadTracker.attachLiveSource(...)`.
2. Tune on-device stereo calibration (`FaceCalibrationProfile`) and optional back-of-head fallback (YOLO head + `uvTo3DInCameraSpace`).
3. Add festive spatial audio SFX (`StageAudio`) for grab swoosh, flight whistle, and hat landing plop.
