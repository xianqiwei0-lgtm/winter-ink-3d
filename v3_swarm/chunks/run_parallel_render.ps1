# V3 Swarm — 3-process parallel 1080p PNG render + VSE audio mux
# Usage: powershell -ExecutionPolicy Bypass -File run_parallel_render.ps1 [-SkipRender] [-SkipMux]
param(
    [switch]$SkipRender,
    [switch]$SkipMux
)
$ErrorActionPreference = "Stop"
$Blender  = "D:\Program Files (x86)\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
$Swarm    = "D:\WXQ77\Blender_Winter_Ink\v3_swarm"
$Blend    = Join-Path $Swarm "winter_swarm_v3.blend"
$Script   = Join-Path $Swarm "assemble_and_render.py"
$Chunks   = Join-Path $Swarm "chunks"
$Frames   = Join-Path $Swarm "frames"
$Ranges   = @(@(1,225), @(226,450))

New-Item -ItemType Directory -Force -Path $Chunks, $Frames | Out-Null
$t0 = Get-Date

if (-not $SkipRender) {
    $procs = @()
    $idx = 0
    foreach ($r in $Ranges) {
        $s = $r[0]; $e = $r[1]
        $log = Join-Path $Chunks ("chunk_{0:D4}_{1:D4}.log" -f $s, $e)
        $err = Join-Path $Chunks ("chunk_{0:D4}_{1:D4}.err.log" -f $s, $e)
        if (Test-Path $log) { Remove-Item $log -Force }
        if (Test-Path $err) { Remove-Item $err -Force }
        $argList = @("-b", "`"$Blend`"", "--python", "`"$Script`"", "--", "--chunk-setup", "--start", "$s", "--end", "$e")
        $p = Start-Process -FilePath $Blender -ArgumentList $argList -NoNewWindow -PassThru `
             -RedirectStandardOutput $log -RedirectStandardError $err
        Write-Host ("Launched chunk {0}..{1} PID={2}" -f $s, $e, $p.Id)
        $procs += $p
        $idx++
        if ($idx -lt $Ranges.Count) {
            # Stagger GPU shader compilation by 10s so both processes don't malloc peak simultaneously
            Start-Sleep -Seconds 10
        }
    }
    $procs | Wait-Process
    $renderSec = ((Get-Date) - $t0).TotalSeconds
    Write-Host ("All chunks finished in {0:N1}s" -f $renderSec)
    foreach ($p in $procs) { Write-Host ("PID {0} exit={1}" -f $p.Id, $p.ExitCode) }
}

$missing = @()
for ($f = 1; $f -le 450; $f++) {
    $fp = Join-Path $Frames ("frame_{0:D4}.png" -f $f)
    if (-not (Test-Path $fp)) { $missing += $f }
}
if ($missing.Count -gt 0 -and (-not $SkipRender)) {
    Write-Host ("Fallback recovery for {0} missing frames ({1}..{2})..." -f $missing.Count, $missing[0], $missing[-1])
    $sMiss = $missing[0]; $eMiss = $missing[-1]
    $log = Join-Path $Chunks "chunk_recovery.log"
    & $Blender -b $Blend --python $Script -- --chunk-setup --start $sMiss --end $eMiss 2>&1 | Out-File -Encoding utf8 $log
    $missing = @()
    for ($f = 1; $f -le 450; $f++) {
        $fp = Join-Path $Frames ("frame_{0:D4}.png" -f $f)
        if (-not (Test-Path $fp)) { $missing += $f }
    }
}
Write-Host ("Missing frames: {0}" -f $missing.Count)
if ($missing.Count -gt 0) { Write-Host ("First missing: {0}" -f ($missing[0..([Math]::Min(9,$missing.Count-1))] -join ",")); exit 2 }

if (-not $SkipMux) {
    $tm = Get-Date
    & $Blender -b --factory-startup --python $Script -- --mux-mp4 2>&1 | Out-File -Encoding utf8 (Join-Path $Chunks "mux.log")
    Write-Host ("Mux finished in {0:N1}s (exit {1})" -f ((Get-Date) - $tm).TotalSeconds, $LASTEXITCODE)
}
Write-Host ("TOTAL wall time {0:N1}s" -f ((Get-Date) - $t0).TotalSeconds)
