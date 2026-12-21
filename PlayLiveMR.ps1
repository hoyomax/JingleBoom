param(
    [switch]$Webcam,
    [switch]$ExitClip,
    [switch]$CrowdClip,
    [switch]$DistantClip,
    [ValidateSet('fusion', 'classic', 'helix', 'nebula')]
    [string]$VfxStyle = 'fusion',
    [switch]$NoHud
)

$ErrorActionPreference = 'Stop'
$uv = "$env:USERPROFILE\.local\bin\uv.exe"
$script = Join-Path $PSScriptRoot 'Tools\LiveMRPlayer\live_mr_player.py'

$extra = @('--loop', '--vfx-style', $VfxStyle)
if ($NoHud) { $extra += '--no-hud' }

if ($Webcam) {
    $src = '0'
    $start = '0'
    $dur = '0'
} elseif ($DistantClip -and (Test-Path (Join-Path $PSScriptRoot 'QA\StreetHatTest\clip_distant_walker.mp4'))) {
    $src = Join-Path $PSScriptRoot 'QA\StreetHatTest\clip_distant_walker.mp4'
    $start = '2.85'
    $dur = '6.35'
} elseif ($ExitClip) {
    $src = Join-Path $PSScriptRoot 'QA\StreetHatTest\clip_street_man.mp4'
    $start = '3.0'
    $dur = '6.5'
} elseif ($CrowdClip -and (Test-Path (Join-Path $PSScriptRoot 'QA\StreetHatTest\clip_crowd_3p.mp4'))) {
    $src = Join-Path $PSScriptRoot 'QA\StreetHatTest\clip_crowd_3p.mp4'
    $start = '0.0'
    $dur = '10.0'
} else {
    $src = Join-Path $PSScriptRoot 'QA\StreetHatTest\clip_coffee.mp4'
    $start = '0.6'
    $dur = '10.0'
}

Write-Host 'Launching XmasSpace Real-Time GPU MR Player (RTX OpenGL + C++17 480Hz + MediaPipe + Doubao + Snowball)...' -ForegroundColor Cyan
Write-Host 'Controls: Left-Drag=Pinch Hat | Right-Click/B=Snowball | W=Swipe Dress-All | D=Doubao Recolor | S/R=Doubao Recall | 1/2/3=VFX' -ForegroundColor Yellow
& $uv run --with moderngl --with glfw --with mediapipe --with opencv-python-headless --with numpy --with Pillow python $script --source $src --start $start --duration $dur @extra
