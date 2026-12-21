# Short on-device MR checks. Use the two published Android App Functions without writing a timeout policy.
param(
    [Parameter(Mandatory)][string]$Device,
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Take,
    [ValidateRange(0,60)][int]$Seconds = 12,
    [switch]$Snap,
    [switch]$SleepAfter
)
$ErrorActionPreference = 'Stop'
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
$pkg = 'com.hoyomax.xmasspace'
$out = Join-Path $PSScriptRoot '../../output/LiveFit'
$movie = Join-Path $out "$Take.mp4"
$remote = '/sdcard/DCIM/ScreenRecording'
if ((Test-Path -LiteralPath $movie) -or (Test-Path -LiteralPath "$out/$Take.log")) { throw 'Choose a new take ID.' }
function Invoke-FitShell([string]$Command) {
    $result = & $adb -s $Device shell $Command
    if ($LASTEXITCODE -ne 0) { throw "Headset command failed: $Command" }
    $result
}
function Invoke-FitRecorder([ValidateSet('Start','Stop')]$Action) {
    $func = "com.pico.assistant.base.intent.actions.SystemControl$($Action)ScreenRecordingImpl#$($Action.ToLower())_screen_recording"
    $response = Invoke-FitShell "cmd app_function execute-app-function --package com.pico.assistant --function '$func' --parameters '{}'"
    $response | Set-Content "$out/$Take-$Action.json"
    $response | Select-Object -First 18 | Write-Host
    if (($response -join '') -notmatch '"code"\s*:\s*\[?\s*"?(0|1007|2000|900001|900002)\b') { throw "Check $Take-$Action.json" }
}
function Get-FitMovies {
    Invoke-FitShell "ls -1 $remote 2>/dev/null || true" | Where-Object { $_ -match '^[^/]+\.mp4$' }
}
function Get-FitLogs {
    $p = Invoke-FitShell "pidof $pkg || true"
    if ($p -match '^\d+$') {
        Invoke-FitShell "logcat --pid=$p -d -t 6000 -s XmasSpace:I AndroidRuntime:E" |
            Set-Content "$out/$Take.log"
        Get-Content "$out/$Take.log" | Select-String 'Fit eye|stereo|exception|failed|exposure|6DoF active|frame error|FATAL' |Select-Object -Last 10
    }
}
$previous = Invoke-FitShell "logcat -t 3000 -s XmasSpace:I | grep '6DoF active=' | tail -1 || true"
$start = Invoke-FitShell "dumpsys power | grep mWakefulness="
try {
    if ($start -notmatch 'Awake') { pico-cli adb shell cmd power wakeup --device $Device }
    Invoke-FitShell "am start -n $pkg/.platform.LaunchActivity"
    $t0 = [Diagnostics.Stopwatch]::StartNew()
    do {
        Start-Sleep -Milliseconds 600
        $pidApp = Invoke-FitShell "pidof $pkg || true"
        if ($pidApp -notmatch '^\d+$') { continue }
        $ready = Invoke-FitShell "logcat --pid=$pidApp -t 2500 -s XmasSpace:I | grep '6DoF active=' | tail -1 || true"
    } until (($ready -and $ready -ne $previous) -or $t0.Elapsed.TotalSeconds -gt 15)
    if (!$ready -or $ready -eq $previous) { throw 'No fresh head detection' }
    $ready
    if ($Seconds -gt 0) {
        $before = @(Get-FitMovies)
        Invoke-FitRecorder Start
        try {
            Start-Sleep -Milliseconds 600
            Invoke-FitShell "am broadcast -a $pkg.DOUBAO_COMMAND -p $pkg --es command 'dress all'"
            Start-Sleep -Seconds $Seconds
        } finally { Invoke-FitRecorder Stop }
    } else {
        Invoke-FitShell "am broadcast -a $pkg.DOUBAO_COMMAND -p $pkg --es command 'dress all'"
    }
    if ($Snap) {
        Invoke-FitShell "sleep 1; am broadcast -a $pkg.DOUBAO_COMMAND -p $pkg --es command diag_snap; sleep 0.5"
        & $adb -s $Device pull "/sdcard/Android/data/$pkg/files/diag_snap.jpg" "$out/$Take.jpg"
        pico-cli capture screenshot --device $Device --out "$out/$Take.jpeg"
    }
    if ($Seconds -gt 0) {
        for ($attempt=0; $attempt -lt 5; $attempt++) {
            Start-Sleep -Seconds 1
            $new = @(Get-FitMovies | Where-Object { $before -notcontains $_ })
            if ($new.Count) { break }
        }
        if ($new.Count -ne 1) { throw "Expected exactly one new screen recording, got $($new.Count)." }
        & $adb -s $Device pull "$remote/$($new[0])" "$movie"
        if ($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $movie).Length -lt 4096) { throw 'No readable video' }
    }
} finally {
    if ($SleepAfter -and $start -match 'Asleep') { pico-cli adb shell cmd power sleep --device $Device }
    Get-FitLogs
    Invoke-FitShell "dumpsys battery | grep -E 'level:|status:'"
}
