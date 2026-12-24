# Restore-OnScriptBackup.ps1: verify and decrypt one dated backup set of OnScript's `data-latest`
# release. Needs only Windows PowerShell 5.1 (stock on Windows 10 and 11), this folder, a backup
# folder, and the key file. No network, no git, no Python, no salt.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File Restore-OnScriptBackup.ps1 -KeyFile K -OutDir OUT
#       newest set under the backup root this script sits in (its parent folder), decrypted to OUT
#   ... -Date 2026-12-21                one particular day
#   ... -VerifyOnly                     check every set (full check with the key), write nothing
#   ... -BackupRoot D:\somewhere        a backup root elsewhere
#
# Exit codes: 0 restored (or all verified); 1 verification or decryption failed; 2 bad arguments.
param(
    [string]$BackupRoot,
    [string]$Date,
    [Parameter(Mandatory)][string]$KeyFile,
    [string]$OutDir,
    [switch]$VerifyOnly
)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path   # PS 5.1: no $PSScriptRoot in param defaults
if (-not $BackupRoot) { $BackupRoot = Split-Path -Parent $here }
Import-Module (Join-Path $here 'OnScriptBackup.psm1') -Force

$sets = @(Get-ChildItem -LiteralPath $BackupRoot -Directory | Where-Object { Test-IsoDate $_.Name } | ForEach-Object Name | Sort-Object)
if (-not $sets.Count) { Write-Output "no dated backup sets under $BackupRoot"; exit 2 }
try { $pass = Read-Passphrase $KeyFile } catch { Write-Output $_.Exception.Message; exit 2 }

if ($VerifyOnly) {
    $bad = 0
    foreach ($d in $sets) {
        $r = Test-BackupCopy -SetDir (Join-Path $BackupRoot $d) -Passphrase $pass
        if ($r.ok) { Write-Output "OK   $d" } else { $bad++; Write-Output "BAD  $d"; $r.problems | ForEach-Object { Write-Output "       $_" } }
    }
    Write-Output "$($sets.Count) set(s), $bad failed"
    if ($bad) { exit 1 } else { exit 0 }
}

if (-not $OutDir) { Write-Output "give -OutDir (an empty folder to restore into) or -VerifyOnly"; exit 2 }
if (-not $Date) { $Date = $sets[-1] }
if ($sets -notcontains $Date) { Write-Output "no set dated $Date; have: $($sets -join ', ')"; exit 2 }
if ((Test-Path -LiteralPath $OutDir) -and @(Get-ChildItem -LiteralPath $OutDir -Force).Count) { Write-Output "$OutDir is not empty; give an empty or new folder"; exit 2 }

$sw = [System.Diagnostics.Stopwatch]::StartNew()
try { $files = Restore-BackupSet -SetDir (Join-Path $BackupRoot $Date) -OutDir $OutDir -Passphrase $pass }
catch { Write-Output "RESTORE FAILED: $($_.Exception.Message)"; exit 1 }
$sw.Stop()
Write-Output "Restored set $Date into $OutDir in $([math]::Round($sw.Elapsed.TotalSeconds, 1)) s:"
$files | ForEach-Object { Write-Output ("  {0,-14} {1,13:N0} bytes  sha256 {2}" -f $_.file, $_.bytes, $_.sha256) }
Write-Output "Each hash equals the .sha256 the release published that day (also written beside each file)."
exit 0
