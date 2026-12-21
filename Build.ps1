[CmdletBinding()]
param(
    [switch]$DebugBuild,
    [switch]$NoelPreview,
    [switch]$Check,
    [switch]$SkipNative,
    [switch]$Offline,
    [switch]$SkipLint,
    [switch]$Install,
    [switch]$Launch
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem

# Match AirHoops toolchain: JDK 21 (PICO Primer), Android SDK 35, NDK 27.2.12479018, Gradle 8.13.
$jdkCandidates = @(
    @(
        "$env:USERPROFILE\.pico\primer-cli\jdk\jdk-21.0.13.1+2",
        $env:JAVA_HOME
    ) | Where-Object { $_ -and (Test-Path (Join-Path $_ 'bin\java.exe')) }
)
if (!$jdkCandidates.Count) { throw 'JDK 21 not found. Install via PICO CLI or set JAVA_HOME.' }
$env:JAVA_HOME = $jdkCandidates[0]

$env:ANDROID_HOME = if ($env:ANDROID_HOME -and (Test-Path $env:ANDROID_HOME)) {
    $env:ANDROID_HOME
} else {
    "$env:LOCALAPPDATA\Android\Sdk"
}
if (!(Test-Path $env:ANDROID_HOME)) { throw "Android SDK not found at $env:ANDROID_HOME" }

$ndkBin = "$env:ANDROID_HOME\ndk\27.2.12479018\toolchains\llvm\prebuilt\windows-x86_64\bin"
$bt = "$env:ANDROID_HOME\build-tools\35.0.0"
$adb = "$env:ANDROID_HOME\platform-tools\adb.exe"
if (!(Test-Path "$ndkBin\clang++.exe")) { throw "NDK 27.2.12479018 clang++ not found at $ndkBin" }
if (!(Test-Path "$bt\apksigner.bat")) { throw "Android build-tools 35.0.0 not found at $bt" }

$buildsDir = Join-Path $PSScriptRoot 'Builds'
New-Item -ItemType Directory -Force -Path $buildsDir | Out-Null

$variant = if ($DebugBuild) { 'debug' } else { 'release' }
$apkName = if ($DebugBuild) { 'JingleBoom-Debug.apk' } else { 'JingleBoom.apk' }
$hashName = if ($DebugBuild) { 'SHA256-Debug.txt' } else { 'SHA256.txt' }
$package = 'com.hoyomax.xmasspace'
$expectedLabel = '圣诞礼炮'

if ($NoelPreview) {
    if ($DebugBuild) { throw 'NoelPreview only supports release builds' }
    $buildsDir = Join-Path $buildsDir 'Noel-C-20261221'
    New-Item -ItemType Directory -Force -Path $buildsDir | Out-Null
    $package = 'com.hoyomax.xmasspace.noelc'
    $expectedLabel = '圣诞礼炮 C'
    $apkName = 'JingleBoom-C.apk'
}
$apk = Join-Path $buildsDir $apkName

if (!$Check) {
    if (!$SkipNative) {
        $nativeOut = Join-Path $PSScriptRoot 'app\src\main\jniLibs\arm64-v8a'
        New-Item -ItemType Directory -Force -Path $nativeOut | Out-Null
        Write-Output 'Building ARM64 C++17 native simulation library (libxmas_sim.so, XR2+ tuned)...'
        & "$ndkBin\clang++.exe" `
            '--target=aarch64-linux-android35' `
            -O3 '-march=armv8.2-a+fp16+dotprod' `
            -fno-math-errno -fno-trapping-math -freciprocal-math -fno-signed-zeros `
            '-flto=thin' '-fvisibility=hidden' '-std=c++17' -shared -fPIC -static-libstdc++ `
            '-Wl,-z,max-page-size=16384,--no-undefined,--gc-sections,--strip-all,-soname,libxmas_sim.so' `
            (Join-Path $PSScriptRoot 'native\sim_bridge.cpp') `
            -llog `
            -o (Join-Path $nativeOut 'libxmas_sim.so')
        if ($LASTEXITCODE -ne 0) { throw 'Native C++17 simulation build failed' }
    }

    $gradleDist = Get-Item "$env:USERPROFILE\.gradle\wrapper\dists\gradle-8.13-*\*\gradle-8.13\bin\gradle.bat" -ErrorAction SilentlyContinue | Select-Object -First 1
    $gradleCmd = if ($gradleDist) { $gradleDist.FullName } else { Join-Path $PSScriptRoot 'gradlew.bat' }

    $tasks = if ($DebugBuild) {
        @(':app:assembleDebug', ':app:testDebugUnitTest')
    } else {
        if ($SkipLint) {
            @(':app:assembleRelease', ':app:testReleaseUnitTest')
        } else {
            @(':app:assembleRelease', ':app:testReleaseUnitTest', ':app:lintVitalRelease')
        }
    }

    # Use an ASCII build directory on Windows when workspace path has non-ASCII characters
    # so Gradle's forked TestWorker AppClassLoader resolves unit-test classes reliably.
    $hasNonAscii = $PSScriptRoot -match '[^\x00-\x7F]'
    $appBuildDir = if ($hasNonAscii) {
        Join-Path $env:TEMP 'xmasspace-gradle-build'
    } else {
        Join-Path $PSScriptRoot 'app\build-local'
    }

    $gradleArgs = @(
        '-p', $PSScriptRoot,
        '--no-daemon',
        '-PxmasLocalInstall=true',
        "-PxmasBuildDir=$appBuildDir",
        '--console=plain'
    )
    if ($NoelPreview) { $gradleArgs += "-PnoelPreview=true" }
    if ($Offline) { $gradleArgs += '--offline' }
    $gradleArgs += $tasks

    Write-Output "Running Gradle ($gradleCmd): $($tasks -join ' ')"
    & $gradleCmd @gradleArgs
    if ($LASTEXITCODE -ne 0) { throw 'Spatial Gradle build failed' }

    $builtApk = Join-Path $appBuildDir "outputs\apk\$variant\app-$variant.apk"
    if (!(Test-Path $builtApk)) { throw "Expected APK missing at $builtApk" }
    Copy-Item -LiteralPath $builtApk -Destination $apk -Force
}

if (!(Test-Path $apk)) { throw "APK not found for verification: $apk" }

# Legacy Android build-tools (aapt.exe) cannot open non-ASCII Windows paths directly.
$verifyApk = $apk
$tempVerifyApk = $null
if ($apk -match '[^\x00-\x7F]') {
    $tempVerifyApk = Join-Path $env:TEMP 'xmasspace-verify.apk'
    Copy-Item -LiteralPath $apk -Destination $tempVerifyApk -Force
    $verifyApk = $tempVerifyApk
}

try {
    # 1. Signature & 16 KiB ZIP alignment verification
    & "$bt\apksigner.bat" verify $verifyApk
    if ($LASTEXITCODE -ne 0) { throw 'APK signature invalid' }

    & "$bt\zipalign.exe" -c -P 16 4 $verifyApk
    if ($LASTEXITCODE -ne 0) { throw 'APK 16 KiB zipalign check failed' }

    # 2. Manifest, permissions, ABI, and Stage metadata verification
    $badging = & "$bt\aapt.exe" dump badging $verifyApk
    if ($LASTEXITCODE -ne 0) { throw 'aapt dump badging failed' }
    if (!$badging[0].Contains("name='$package'")) { throw "Unexpected package id: $($badging[0])" }
    $labels = @($badging | Where-Object { $_ -match '^application-label(?:-[^:]+)?:' })
    if (!$labels.Count -or ($labels | Where-Object { $_ -notmatch ":'$expectedLabel'$" })) {
        throw "Unexpected application label: $($labels -join '; ')"
    }
    foreach ($req in 'HAND_TRACKING', 'EYE_TRACKING', 'SPATIAL_DATA', 'CAMERA', 'arm64-v8a') {
        if (!($badging -match $req)) { throw "Missing required badging entry: $req" }
    }

    $xml = & "$bt\aapt.exe" dump xmltree $verifyApk AndroidManifest.xml
    foreach ($meta in 'pico.spatial.stage.id', 'pico.spatial.stage.upperlimb', 'pico.spatial.use_experimental_api') {
        if (!($xml -match [regex]::Escape($meta))) { throw "Missing required manifest metadata: $meta" }
    }
    Write-Output "Verified application $package / $expectedLabel (arm64-v8a)"

    # 3. Native JNI symbol export & 3D asset checks from packaged APK
    $zip = [IO.Compression.ZipFile]::OpenRead($apk)
    try {
        $required = @(1..12 | ForEach-Object { "assets/winter/hat_$_.glb" }) +
            @('ball01.glb','ball02.glb','ball03.glb','catalogue.json','motion.f32','fear.f32','grip.bin' |
                ForEach-Object { "assets/winter/$_" }) +
            @('snow','pig','clock','cookie','coal','turkey' | ForEach-Object { "assets/props/$_.glb" }) +
            @(0..17 | ForEach-Object { "assets/volume04/$_.glb" }) +
            @('Noel_Rig.glb','jet_b.bin','jet_core.png','jet_veil.png','jet_mist.png','jet_ground.png','jet_flux.png','led_lens.png','aurum.png','honey.bin','honey.png','honey_air.png' |
                ForEach-Object { "assets/noel/$_" }) +
            @('assets/volume04/flight.png') +
            @('HOYO-BooM.glb','SideGrip.glb','landing.bin','controls.bin','docks.bin','parcel.bin' |
                ForEach-Object { "assets/launcher/$_" })
        foreach ($key in $required) {
            $entry = $zip.GetEntry($key)
            $minimum = if ($key -eq 'assets/launcher/docks.bin') { 360 } else { 512 }
            if (!$entry -or $entry.Length -lt $minimum) { throw "Missing or invalid game asset $key" }
        }
        $obsolete = @($zip.Entries | Where-Object { $_.FullName -match '^assets/(santa_hat\.glb|hats/.+\.glb|hat_color_\d+\.png)$' })
        if ($obsolete.Count) { throw "Obsolete hat assets in APK: $($obsolete.FullName -join ', ')" }
        if ($zip.GetEntry('assets/volume04/heights.bin').Length -ne 48) { throw 'Invalid Volume04 hat heights' }
        if ($zip.GetEntry('assets/blessings/blessing_flipbook_00.png')) { throw 'Retired atlas included in APK' }
        if ($zip.GetEntry('assets/opening/body.glb')) { throw 'Retired opening basket included in APK' }
        if ($zip.GetEntry('assets/noel/jet_d.bin')) { throw 'Unexpected old variant D in APK' }
        Write-Output 'Verified twelve winter hats, motion, grip, three ornaments, six throwables, Noel, launcher and Volume04'

        $libEntry = $zip.GetEntry('lib/arm64-v8a/libxmas_sim.so')
        if (!$libEntry) { throw 'Missing lib/arm64-v8a/libxmas_sim.so in APK' }
        $extractedSo = Join-Path $PSScriptRoot 'QA\installed-sim.so'
        [IO.Compression.ZipFileExtensions]::ExtractToFile($libEntry, $extractedSo, $true)
        $syms = & "$ndkBin\llvm-readelf.exe" --dyn-syms -W $extractedSo
        foreach ($fn in 'version', 'reset', 'seed', 'recenter', 'setFloor', 'tick') {
            $pattern = "GLOBAL.*DEFAULT\s+\d+\s+Java_com_hoyomax_xmasspace_spatial_NativeBridge_$fn$"
            if (!($syms -match $pattern)) { throw "Missing exported JNI symbol: $fn" }
        }
        Write-Output 'Verified all 6 JNI exports in packaged libxmas_sim.so'
    } finally {
        $zip.Dispose()
    }

    # 4. Strict 16 KiB ELF segment & RELRO page-size check
    & (Join-Path $PSScriptRoot 'QA\CheckPageSize.ps1') -Apk $apk
    if ($LASTEXITCODE -ne 0) { throw '16 KiB ELF check failed' }
} finally {
    if ($tempVerifyApk -and (Test-Path $tempVerifyApk)) {
        Remove-Item -LiteralPath $tempVerifyApk -Force -ErrorAction SilentlyContinue
    }
}

# 5. Record SHA256 digest
$sha = (Get-FileHash -LiteralPath $apk -Algorithm SHA256).Hash
"$sha  $apkName" | Set-Content -LiteralPath (Join-Path $buildsDir $hashName) -Encoding ascii
Write-Output "Verified $apk ($sha)"

if ($Install -or $Launch) {
    if (!(Test-Path $adb)) { throw "adb not found at $adb" }
    if ($Install) {
        & $adb install -r $apk
        if ($LASTEXITCODE -ne 0) { throw 'adb install failed' }
    }
    if ($Launch) {
        & $adb shell am start -n "$package/com.hoyomax.xmasspace.platform.LaunchActivity"
        if ($LASTEXITCODE -ne 0) { throw 'adb launch failed' }
    }
}
