# Install-DailyBackup.ps1: the ONE command that turns the daily encrypted copy on for this machine.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File Install-DailyBackup.ps1
#
# What it does, in order (and nothing else):
#   1. Copies the job (this folder's OnScriptBackup.psm1, Invoke-DailyBackup.ps1,
#      Restore-OnScriptBackup.ps1, RESTORE.md) to <data root>\_admin\daily-backup\.
#   2. Creates the backup key <data root>\_admin\keys\daily-backup.key if it does not exist yet
#      (32 random bytes, base64), readable only by you. An existing key is never replaced. The key is
#      never printed. Keep a copy OFF this machine (see RESTORE.md): without it no copy can be read.
#   3. Writes <data root>\_admin\daily-backup\settings.json: copies go to
#      <data root>\backups\data-latest-daily, the second copy to the media server over the SSH you
#      already use, into D:\Backups\OnScript-daily (deliberately NOT inside the Syncthing
#      receive-only folder D:\Backups\OnScript, whose "Revert Local Changes" would delete them).
#      The media server is found from Syncthing: the other device of folder `onscript-offmachine`.
#   4. Checks that SSH to it works without a password prompt (read-only `echo`).
#   5. Registers the Task Scheduler task "OnScript data-latest daily encrypted copy", daily at
#      13:17, runs when you are logged on (like the weekly task), catches up after a missed run.
#   6. Starts the task once now, so the first copy (and its second copy) exist today.
# It does not touch the weekly task, Syncthing, or anything already in the data root.
param(
    [string]$DataRoot = $(if ($env:ONSCRIPT_DATA_ROOT) { $env:ONSCRIPT_DATA_ROOT } else { 'H:\onscript-data' }),
    [string]$MediaServer,
    [string]$RemotePath = 'D:\Backups\OnScript-daily',
    [string]$At = '13:17',
    [string]$TaskName = 'OnScript data-latest daily encrypted copy',
    [switch]$NoRunNow
)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Import-Module (Join-Path $here 'OnScriptBackup.psm1') -Force

function Say([string]$m) { Write-Output $m }

if (-not (Test-Path -LiteralPath $DataRoot)) { throw "data root $DataRoot does not exist" }

# ---- find the media server: the other device sharing the onscript-offmachine Syncthing folder ----
if (-not $MediaServer) {
    $cfg = @("$env:LOCALAPPDATA\Syncthing\config.xml", "$env:APPDATA\Syncthing\config.xml") | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (-not $cfg) { throw "could not find the Syncthing config to locate the media server; run again with -MediaServer NAME" }
    [xml]$x = Get-Content -LiteralPath $cfg -Raw
    $folder = @($x.configuration.folder | Where-Object { $_.id -eq 'onscript-offmachine' })[0]
    if (-not $folder) { throw "Syncthing has no folder 'onscript-offmachine'; run again with -MediaServer NAME" }
    $names = @(foreach ($d in $folder.device) { $id = $d.id; @($x.configuration.device | Where-Object { $_.id -eq $id })[0].name })
    $peers = @($names | Where-Object { $_ -and $_ -ne $env:COMPUTERNAME })
    if ($peers.Count -ne 1) { throw "expected one other device on 'onscript-offmachine', found $($peers.Count); run again with -MediaServer NAME" }
    $MediaServer = $peers[0]
}
Say "Second copy goes to $MediaServer at $RemotePath (over SSH)."

# ---- 4. SSH must work non-interactively (read-only check) ----------------------------------------
if (-not (Test-SshReachable $MediaServer)) { throw "SSH to $MediaServer did not work without a password prompt; nothing was installed" }

# ---- 1. install the job ---------------------------------------------------------------------------
$job = Join-Path $DataRoot '_admin\daily-backup'
New-Item -ItemType Directory -Force -Path $job | Out-Null
foreach ($f in 'OnScriptBackup.psm1', 'Invoke-DailyBackup.ps1', 'Restore-OnScriptBackup.ps1', 'RESTORE.md') {
    Copy-Item -LiteralPath (Join-Path $here $f) -Destination $job -Force
}

# ---- 2. the key (created once, never replaced, never printed) -------------------------------------
$keys = Join-Path $DataRoot '_admin\keys'
New-Item -ItemType Directory -Force -Path $keys | Out-Null
$key = Join-Path $keys 'daily-backup.key'
if (Test-Path -LiteralPath $key) { Say "Using the existing key at $key (not replaced)." }
else {
    [System.IO.File]::WriteAllText($key, (New-RandomPassphrase) + "`n", (New-Object System.Text.UTF8Encoding($false)))
    & icacls.exe $key /inheritance:r /grant:r "$($env:USERNAME):(R,W)" | Out-Null
    Say "Created a new key at $key (readable only by $env:USERNAME). Save a copy OFF this machine today."
}
$keyId = Get-KeyId (Read-Passphrase $key)

# ---- 3. settings ----------------------------------------------------------------------------------
$settings = [ordered]@{
    Primary = (Join-Path $DataRoot 'backups\data-latest-daily')
    KeyFile = $key
    SecondCopy = [ordered]@{ kind = 'ssh'; host = $MediaServer; path = $RemotePath }
    Repo = 'mlawsonking/onscript'; Tag = 'data-latest'
    KeepDaily = 14; KeepMonthly = 12; MaxDeletesPerRun = 5
    DownloadAttempts = 3; RetryDelaySeconds = 600; StaleSourceWarnDays = 3
}
Write-Utf8File (Join-Path $job 'settings.json') (($settings | ConvertTo-Json -Depth 4) + "`n")

# ---- 5. the scheduled task ------------------------------------------------------------------------
$ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$action = New-ScheduledTaskAction -Execute $ps -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$(Join-Path $job 'Invoke-DailyBackup.ps1')`""
$trigger = New-ScheduledTaskTrigger -Daily -At $At
# Priority 5 is an ordinary program's. The default for a task, 7, waits behind everything else: the first run on
# 2026-12-27 stalled for eight minutes on a two-second call while the machine was fully busy.
$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -Priority 5 -ExecutionTimeLimit (New-TimeSpan -Hours 3) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $set `
    -Description 'Daily dated, encrypted, checksummed copy of the OnScript data-latest release, 14 daily + 12 monthly, second copy on the media server. Status: <data root>\backups\data-latest-daily\STATUS.json' -Force | Out-Null
Say "Registered '$TaskName', daily at $At. Key id $keyId (an identifier, not the key)."

# ---- 6. first run ---------------------------------------------------------------------------------
if (-not $NoRunNow) {
    Start-ScheduledTask -TaskName $TaskName
    Say "Started the first run now. Its result lands in $($settings.Primary)\STATUS.json in a few minutes."
}
Say "The weekly task 'OnScript data-latest weekly copy' is unchanged."
