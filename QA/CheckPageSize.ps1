# Verify ARM64 ELF LOAD and RELRO 16 KiB alignment inside the packaged APK.
# Matches AirHoops QA/CheckPageSize.ps1 strict verification rules.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Apk
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem

$page = 16384
$zip = [IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $Apk).Path)
try {
    $libs = @($zip.Entries | Where-Object { $_.FullName -like 'lib/arm64-v8a/*.so' })
    if (!$libs.Count) { throw 'Missing arm64-v8a libraries' }
    foreach ($lib in $libs) {
        $inputStream = $lib.Open()
        $memory = [IO.MemoryStream]::new()
        try {
            $inputStream.CopyTo($memory)
            $data = $memory.ToArray()
        } finally {
            $memory.Dispose()
            $inputStream.Dispose()
        }
        if ($data.Length -lt 64 -or
            [BitConverter]::ToUInt32($data, 0) -ne 0x464c457f -or
            $data[4] -ne 2 -or $data[5] -ne 1 -or
            [BitConverter]::ToUInt16($data, 18) -ne 183) {
            throw "Invalid ARM64 ELF in $($lib.Name)"
        }
        $start = [BitConverter]::ToUInt64($data, 32)
        $stride = [BitConverter]::ToUInt16($data, 54)
        $count = [BitConverter]::ToUInt16($data, 56)
        if ($stride -lt 56 -or $start + $stride * $count -gt $data.Length) {
            throw "Invalid program headers in $($lib.Name)"
        }
        $loads = @()
        $relro = @()
        $issues = @()
        for ($i = 0; $i -lt $count; ++$i) {
            $at = [int]($start + $i * $stride)
            $type = [BitConverter]::ToUInt32($data, $at)
            if ($type -ne 1 -and $type -ne 0x6474e552) { continue }
            $flags = [BitConverter]::ToUInt32($data, $at + 4)
            $offset = [BitConverter]::ToUInt64($data, $at + 8)
            $v = [BitConverter]::ToUInt64($data, $at + 16)
            $size = [BitConverter]::ToUInt64($data, $at + 40)
            $align = [BitConverter]::ToUInt64($data, $at + 48)
            if ($type -eq 1) {
                if ($align -lt $page -or $align % $page -ne 0) { $issues += 'LOAD alignment' }
                if ($offset % $page -ne $v % $page) { $issues += 'LOAD offset' }
                $loads += @{ start = $v; end = $v + $size; write = ($flags -band 2) }
            } elseif ($size -gt 0) {
                $relro += @{ start = $v; end = $v + $size }
            }
        }
        if (!$loads.Count) { throw "No PT_LOAD in $($lib.Name)" }
        foreach ($r in $relro) {
            if ($r.end % $page -eq 0) { continue }
            $nextPage = $r.end + $page - ($r.end % $page)
            foreach ($load in $loads) {
                if ($load.write -and $load.end -gt $r.end -and $load.start -lt $nextPage) {
                    $issues += 'RELRO overlap'
                }
            }
        }
        if ($issues.Count) {
            $summary = "$($lib.Name) - " + (($issues | Sort-Object -Unique) -join ', ')
            throw "Not 16 KiB compatible: $summary"
        }
        Write-Output "16 KiB ELF OK $($lib.Name)"
    }
} finally {
    $zip.Dispose()
}
