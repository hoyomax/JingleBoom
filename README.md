# 圣诞礼炮 · JingleBoom

PICO Space Pro 混合现实游戏，当前版本 **V1.0.8**，内部构建号 **110**。Android 应用 ID 为 `com.hoyomax.xmasspace`，目标架构为 `arm64-v8a`。

![圣诞礼炮](logo/JingleBoom-Poster.jpg)

## 游戏操作

1. 允许相机与空间追踪权限。打响指或使用开始按钮，礼炮落下，浮空轮盘降到左手边。
2. 用右手吸附礼炮，右前臂控制炮口。左手张开，上下拨动轮盘，或者捏住摇柄转动。捏住底部任一推进器可以移动整机。
3. 左手伸出一根食指按住图标约 1.5 秒。金色糖浆由下往上填满后，道具从右侧出口出现。捏住它可以转动查看，送进礼炮装填口再松手。
4. 用红色激光瞄准。短按礼炮红色按钮，松手发射。长按满 3 秒会开舱清弹，保留已经戴好的帽子。
5. 18 格包含 8 顶普通帽子、9 种全头套和 1 个雪球。可穿戴道具命中真人后触发祝福，同一个人可以换帽。落空不触发佩戴祝福。雪球命中时碎开。

## 从 Git 构建

在仓库根目录执行命令。工程自带 Gradle Wrapper、运行时美术、ONNX Runtime AAR 和可直接打包的 ARM64 原生库。普通构建无需额外拷贝素材或生成模型。首次构建需要访问公开的 Gradle、Google、Maven Central 和 PICO 依赖仓库。

| 组件 | 版本 |
| --- | --- |
| Gradle / Android Gradle Plugin | 8.13 / 8.13.2 |
| PICO Spatial SDK / Kotlin | 6.3.4 / 2.1.20 |
| Android SDK / Build Tools | 35 / 35.0.0 |
| Java / Kotlin 字节码目标 | 11 |
| Windows 原生重编译 | JDK 21、NDK 27.2.12479018、PowerShell 7 |

安装 JDK 和 Android SDK 后设置 `JAVA_HOME`、`ANDROID_HOME`。仓库中不含本机 SDK 路径和签名密钥。

### 平台签名用包

在 Linux 或 macOS 使用以下命令。

```sh
./gradlew assembleRelease
```

Windows 使用以下命令。

```powershell
.\gradlew.bat assembleRelease
```

默认生成一个待签名的 `app/build/outputs/apk/release/app-release-unsigned.apk`。此路径不使用本机测试签名。平台分发签名和本机调试签名可能不同。

### 本机安装测试包

在 Windows 运行以下命令会重编原生库、执行单元测试和 Release 关键 Lint 检查，并检查签名、16 KiB 页对齐、JNI 导出与资源。生成的 `Builds/JingleBoom.apk` 使用本机调试签名。使用新机器生成的签名可能无法覆盖另一台机器的安装包。

```powershell
.\Build.ps1
.\Build.ps1 -Check
```

依赖已缓存时可使用 `.\Build.ps1 -Offline`。修改 `native/` 后应重新生成并提交 `app/src/main/jniLibs/arm64-v8a/libxmas_sim.so`。不要向 Git 添加调试密钥、`local.properties` 或 APK。

## 验证与交接

- 在根目录运行 `.\gradlew.bat testReleaseUnitTest lintVitalRelease` 可单独验证 Kotlin 行为和 Release 关键 Lint 检查。
- 使用 `Build.ps1` 构建后，运行 `python Tools/Noel/check_release.py` 复核资源、祝福映射、模型层级、音效和测试报告。所需的美术工具依赖见 `Tools/Noel/`。
- C++17 测试入口为 `native/verify_sim.cpp`、`native/verify_crowd.cpp`、`native/verify_hood_salutes.cpp`、`Tools/GiftPile/verify_launcher.cpp`、`Tools/Headwear/verify_hoods.cpp`、`Tools/Noel/verify_hat_targets.cpp` 和 `Tools/Noel/verify_frame.cpp`。每个源文件单独编译为可执行文件，保留断言。桌面模拟只验证算法与数据，头显实机用于检查最终亮度、遮挡和手势。
- `app/src/main/assets/` 存放运行素材，`Art/` 和 `Tools/` 保留可编辑资产及制作工具，`logo/` 存放图标、海报和六张玩法介绍图。旧开场和旧祝福资源留在工程中，正式包使用轮盘和 Volume04。
- 实拍测试片段、设备日志、历史安装包和个人环境配置仅留本地。使用 `QA/StreetHatTest/` 的离线测试时需自行准备获授权的视频。

### 真人佩戴链路回归

在 Windows x64 Visual Studio Developer PowerShell 中设置 JDK 21 和 Android SDK 环境，然后运行 `.\Tools\Noel\Run-WearReplay.ps1`。已有依赖缓存时可加 `-Offline`。脚本用桌面 JNI 编译与 ARM64 共用的 C++ 源码，只替代 Android 的日志输出，生成物位于 Builds 目录。

回放以 60、72、90、120 Hz 驱动 Kotlin 瞄准、JNI 飞行、佩戴和祝福触发。覆盖 17 款穿戴道具、慢速检测、近距离手腕偏移、转身、目标丢失或更换、5 人连续换帽和独立的雪球击碎。模拟输入不包含真人影像。头显上的真实识别率、遮罩和文字可见性仍需实测。
