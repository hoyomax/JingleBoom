# Run from an x64 Visual Studio Developer PowerShell with JDK 21 and Android SDK 35.
# Only Android logging is stubbed. sim_bridge.cpp, the frame layout and the simulation
# are compiled from the same sources as the ARM64 game.
[CmdletBinding()]
param([switch]$Offline)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot/../..").Path
if(!(Get-Command cl.exe -ErrorAction SilentlyContinue)){throw 'Use x64 Visual Studio Developer PowerShell.'}
if(!(Test-Path "$env:JAVA_HOME/include/win32/jni_md.h")){throw 'Set JAVA_HOME to a Windows JDK 21.'}
$hostDir=Join-Path $root 'Builds/host-replay'
New-Item -Path "$hostDir/android" -ItemType Directory -Force | Out-Null
Set-Content -LiteralPath "$hostDir/android/log.h" -Value '#define __android_log_print(...) ((void)0)' -Encoding ascii
Push-Location -LiteralPath $root
try {
    & cl.exe /LD /std:c++17 /utf-8 /nologo /O2 /EHsc "/I$hostDir" "/I$env:JAVA_HOME/include" "/I$env:JAVA_HOME/include/win32" `
        "/Fe:$hostDir/xmas_sim.dll" "/Fo:$hostDir/sim.obj" native/sim_bridge.cpp /link "/IMPLIB:$hostDir/xmas_sim.lib"
    if($LASTEXITCODE){throw 'Host JNI compilation failed'}
    $flags=@('-I','Tools/Noel/WearReplay.gradle',"-Dwear.native.dir=$hostDir",':app:wearReplay','--no-daemon','--console=plain')
    if($Offline){$flags+='--offline'}
    & ./gradlew.bat @flags
    if($LASTEXITCODE){throw 'Wear replay failed'}
} finally {
    Pop-Location
}
