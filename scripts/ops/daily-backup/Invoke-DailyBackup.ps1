# Invoke-DailyBackup.ps1: the daily job. One run makes (at most) one dated, encrypted, checksummed
# copy of the public `data-latest` release, verifies it, sends a second copy to the second-copy
# location and verifies it there, then applies 14 daily + 12 monthly retention at each location.
#
# Run by Task Scheduler ("OnScript data-latest daily encrypted copy") once installed with
# Install-DailyBackup.ps1. Settings come from settings.json beside this script.
#
# SAFETY RULES, each enforced below:
#   - A failed download, a hash mismatch, or a failed verification never prunes anything and never
#     leaves a dated folder behind: work happens in <root>\.incoming and only a verified set is
#     renamed to its date.
#   - A location is pruned only after it holds a verified set for today, and at most
#     MaxDeletesPerRun sets go in one run.
#   - The clock may not run backwards: if a set newer than today exists, the run stops.
#   - A second run on the same day re-verifies today's set and does not replace a good one.
#   - Any failure exits non-zero AND writes STATUS.json with result "failed" and the step.
#
# Exit codes: 0 ok; 10 settings or key; 11 another run holds the lock, or the clock is behind the
# newest set; 20 download failed; 21 the release's assets did not match their own published hashes
# (after retries); 22 the release is under half the size of the largest set (nothing stored, nothing
# pruned); 30 the new set failed verification; 40 second copy failed; 50 prune failed;
# 45 today's copy is good at every location, but an older set there is damaged (named in STATUS.json);
# 99 anything unexpected.
param(
    [string]$SettingsFile,
    [string]$Today = (Get-Date -Format 'yyyy-MM-dd')
)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path   # PS 5.1: no $PSScriptRoot in param defaults
if (-not $SettingsFile) { $SettingsFile = Join-Path $here 'settings.json' }
Import-Module (Join-Path $here 'OnScriptBackup.psm1') -Force

$state = [ordered]@{
    result = 'failed'; date = $Today; step = 'settings'; exit_code = 99; message = ''
    started_utc = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'); finished_utc = $null
    primary = $null; second_copy = $null; source = $null; warnings = @()
}
$S = $null; $log = $null; $lock = $null

function Log([string]$m) {
    $line = "$(Get-Date -Format s) $m"
    Write-Output $line
    if ($script:log) { Add-Content -LiteralPath $script:log -Value $line -Encoding UTF8 }
}
function Write-Status {
    if (-not $S) { return }
    $state.finished_utc = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    $p = Join-Path $S.Primary 'STATUS.json'
    Write-Utf8File "$p.tmp" (($state | ConvertTo-Json -Depth 6) + "`n")
    Move-Item -LiteralPath "$p.tmp" -Destination $p -Force
}
function Fail([string]$step, [int]$code, [string]$msg) {
    $state.step = $step; $state.exit_code = $code; $state.message = $msg; $state.result = 'failed'
    Log "FAILED at $step (exit $code): $msg"
    try { Write-Status } catch { Write-Output "could not write STATUS.json: $($_.Exception.Message)" }
    if ($lock) { $lock.Dispose() }
    exit $code
}

try {
    # ---- settings and key ------------------------------------------------------------------
    if (-not (Test-Path -LiteralPath $SettingsFile)) { Write-Output "settings file not found: $SettingsFile"; exit 10 }
    $S = [System.IO.File]::ReadAllText($SettingsFile) | ConvertFrom-Json
    foreach ($k in 'Primary', 'KeyFile') { if (-not $S.$k) { Write-Output "settings.json lacks $k"; exit 10 } }
    $def = @{ Repo = 'mlawsonking/onscript'; Tag = 'data-latest'; KeepDaily = 14; KeepMonthly = 12
              MaxDeletesPerRun = 5; DownloadAttempts = 3; RetryDelaySeconds = 600; SourceDir = ''; SecondCopy = $null
              StaleSourceWarnDays = 3; Iterations = 600000 }
    foreach ($k in $def.Keys) { if (-not ($S.PSObject.Properties.Name -contains $k)) { $S | Add-Member -NotePropertyName $k -NotePropertyValue $def[$k] } }
    New-Item -ItemType Directory -Force -Path $S.Primary | Out-Null
    $log = Join-Path $S.Primary 'backup.log'
    if (-not (Test-IsoDate $Today)) { Fail 'settings' 10 "bad -Today '$Today'" }
    $primary = @{ kind = 'local'; path = $S.Primary }
    $second = $null
    if ($S.SecondCopy) { $second = @{ kind = [string]$S.SecondCopy.kind; host = [string]$S.SecondCopy.host; path = [string]$S.SecondCopy.path } }
    if (($S.PSObject.Properties.Name -contains 'SshExe') -and $S.SshExe) { Set-BackupTransportTools $S.SshExe $S.ScpExe }  # tests only
    try { $pass = Read-Passphrase $S.KeyFile } catch { Fail 'key' 10 $_.Exception.Message }

    # ---- one run at a time -------------------------------------------------------------------
    try { $lock = [System.IO.File]::Open((Join-Path $S.Primary '.lock'), 'OpenOrCreate', 'ReadWrite', 'None') }
    catch { Fail 'lock' 11 'another backup run holds the lock' }
    Log "START daily copy for $Today -> $($S.Primary)"

    # ---- the clock may not run backwards -----------------------------------------------------
    $have = @(Get-LocationSets $primary)
    $newest = @($have | Sort-Object -Descending)[0]
    if ($newest -and $newest -gt $Today) { Fail 'clock' 11 "a set dated $newest exists but today is $Today; refusing to write or prune until the clock is checked" }

    # ---- today's set: reuse a good one, otherwise build it -----------------------------------
    $todayDir = Join-Path $S.Primary $Today
    $made = $false
    if ($have -contains $Today) {
        $state.step = 'reverify'
        $chk = Test-BackupCopy -SetDir $todayDir -Passphrase $pass
        if ($chk.ok) { Log "today's set already exists and passes full verification; not replaced" }
        else {
            $bad = "$todayDir.bad-$(Get-Date -Format HHmmss)"
            Log ("today's existing set FAILED verification (" + ($chk.problems -join '; ') + "); moving it aside to $(Split-Path -Leaf $bad)")
            Move-Item -LiteralPath $todayDir -Destination $bad
            $state.warnings += "an earlier set for $Today failed verification and was kept aside as $(Split-Path -Leaf $bad)"
        }
    }
    if (-not (Test-Path -LiteralPath $todayDir)) {
        $inc = Join-Path $S.Primary '.incoming'
        if (Test-Path -LiteralPath $inc) { Remove-Item -LiteralPath $inc -Recurse -Force }   # leftovers of a failed run: never a copy
        $src = Join-Path $inc 'src'
        $files = 'raw.tar.gz', 'raw.tar.gz.sha256', 'state.tar.gz', 'state.tar.gz.sha256'
        $okSource = $false
        for ($attempt = 1; $attempt -le [int]$S.DownloadAttempts -and -not $okSource; $attempt++) {
            $state.step = 'download'
            if (Test-Path -LiteralPath $src) { Remove-Item -LiteralPath $src -Recurse -Force }
            New-Item -ItemType Directory -Force -Path $src | Out-Null
            foreach ($f in $files) {
                $out = Join-Path $src $f
                if ($S.SourceDir) {
                    try { Copy-Item -LiteralPath (Join-Path $S.SourceDir $f) -Destination $out -ErrorAction Stop }
                    catch { Fail 'download' 20 "copy of $f from the source folder failed" }
                }
                else {
                    $url = "https://github.com/$($S.Repo)/releases/download/$($S.Tag)/$f"
                    & curl.exe --fail --location --silent --show-error --retry 4 --retry-delay 15 --output "$out" $url
                    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $out)) { Fail 'download' 20 "download of $f failed (curl exit $LASTEXITCODE)" }
                }
            }
            # The release republishes its two assets about an hour apart; a copy that straddles
            # that window has an asset that disagrees with its sidecar. Retry; never store it.
            $mismatch = @()
            foreach ($a in 'raw.tar.gz', 'state.tar.gz') {
                if ((Get-Sha256Hex (Join-Path $src $a)) -ne (Read-PublishedSha256 (Join-Path $src "$a.sha256"))) { $mismatch += $a }
            }
            if ($mismatch.Count -eq 0) { $okSource = $true; Log "downloaded and matched published hashes (attempt $attempt)" }
            else {
                Log "attempt ${attempt}: published hash mismatch for $($mismatch -join ', ')"
                if ($attempt -lt [int]$S.DownloadAttempts) { Start-Sleep -Seconds ([int]$S.RetryDelaySeconds) }
            }
        }
        if (-not $okSource) { Fail 'source-hash' 21 "release assets did not match their published .sha256 after $($S.DownloadAttempts) attempts; nothing stored, nothing pruned" }

        # A release that shrank by more than half is a broken build until someone looks. Storing it
        # would start the clock on pruning the good sets.
        # Compared with the largest copy held, not the newest: a damaged set may have lost its files,
        # and a small release stored once must not become the new measure.
        if ($newest) {
            foreach ($a in 'raw.tar.gz', 'state.tar.gz') {
                $held = @($have | ForEach-Object { Get-Item -LiteralPath (Join-Path $S.Primary "$_\$a.enc") -ErrorAction SilentlyContinue } |
                    Sort-Object Length -Descending)[0]
                $now = (Get-Item -LiteralPath (Join-Path $src $a)).Length
                if ($held -and $now -lt $held.Length * 0.5) {
                    Fail 'source-size' 22 "$a is $now bytes; the set of $($held.Directory.Name) holds $($held.Length). Nothing stored, nothing pruned. If the smaller release is right, move the older sets aside and run again"
                }
            }
        }

        $state.step = 'encrypt'
        $setInc = Join-Path $inc $Today
        $srcUrl = "https://github.com/$($S.Repo)/releases/tag/$($S.Tag)"
        New-BackupSet -SourceDir $src -SetDir $setInc -Date $Today -Passphrase $pass -SourceUrl $srcUrl -Iterations ([int]$S.Iterations) | Out-Null
        Remove-Item -LiteralPath $src -Recurse -Force    # plaintext never stays on disk past this point

        $state.step = 'verify'
        $chk = Test-BackupCopy -SetDir $setInc -Passphrase $pass
        if (-not $chk.ok) { Fail 'verify' 30 ("new set failed full verification after write: " + ($chk.problems -join '; ')) }
        Move-Item -LiteralPath $setInc -Destination $todayDir
        Remove-Item -LiteralPath $inc -Recurse -Force
        $chk = Test-BackupCopy -SetDir $todayDir     # again, at its final name
        if (-not $chk.ok) { Fail 'verify' 30 ("set failed verification after rename: " + ($chk.problems -join '; ')) }
        $made = $true
        Log "made and verified $Today"
    }
    $m = [System.IO.File]::ReadAllText((Join-Path $todayDir 'MANIFEST.json')) | ConvertFrom-Json
    $state.source = [ordered]@{ assets = @($m.source.assets | ForEach-Object { [ordered]@{ name = $_.name; bytes = $_.bytes; sha256 = $_.sha256 } }); made_this_run = $made }

    # ---- liveness of the SOURCE (Art. XVI): is the release itself still advancing? -------------
    $prev = @($have | Where-Object { $_ -lt $Today } | Sort-Object -Descending)
    $same = 0
    foreach ($d in $prev) {
        $pm = Join-Path (Join-Path $S.Primary $d) 'MANIFEST.json'
        if (-not (Test-Path -LiteralPath $pm)) { break }
        $pmj = [System.IO.File]::ReadAllText($pm) | ConvertFrom-Json
        $a = (@($pmj.source.assets | ForEach-Object sha256) -join ','); $b = (@($m.source.assets | ForEach-Object sha256) -join ',')
        if ($a -eq $b) { $same++ } else { break }
    }
    $state.source.identical_to_previous_sets = $same
    if ($same -ge [int]$S.StaleSourceWarnDays) {
        $state.warnings += "the release has not changed for $same consecutive sets: the pipeline may have stopped publishing (backup itself is fine)"
    }

    # ---- tools travel with the copies --------------------------------------------------------
    $tools = Join-Path $here 'restore-tools'
    if (-not (Test-Path -LiteralPath $tools)) { $tools = $here }
    $toolStage = Join-Path ([IO.Path]::GetTempPath()) ("onscript-tools-" + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $toolStage | Out-Null
    foreach ($t in 'OnScriptBackup.psm1', 'Restore-OnScriptBackup.ps1', 'RESTORE.md') {
        $tp = Join-Path $tools $t
        if (Test-Path -LiteralPath $tp) { Copy-Item -LiteralPath $tp -Destination $toolStage }
    }
    Send-ToolsToLocation $primary $toolStage

    # ---- second copy, BEFORE any pruning at either location (review 2026-12-22) ----------------
    if (-not $second) { $state.warnings += 'no second copy is configured'; }
    else {
        $state.step = 'second-copy'
        try {
            $remoteSets = @(Get-LocationSets $second)
            $needSend = $true
            if ($remoteSets -contains $Today) {
                $rc = Test-LocationSet $second $Today $null
                if ($rc.ok) { $needSend = $false; Log "second copy already holds a verified $Today" }
                else { Log ("second copy's $Today failed verification (" + ($rc.problems -join '; ') + "); resending"); Remove-LocationSet $second $Today }
            }
            # The same size rule against the second copy, by its own manifests: a new or emptied primary
            # has nothing to compare with, and pruning here would follow the small set.
            if ($needSend -and $remoteSets.Count) {
                $rm = $null
                foreach ($d in @($remoteSets | Sort-Object -Descending)) {
                    $rmFile = Join-Path $toolStage "manifest-$d.json"
                    try { Copy-FromLocation $second "$d\MANIFEST.json" $rmFile; $rm = [IO.File]::ReadAllText($rmFile) | ConvertFrom-Json } catch { $rm = $null }
                    Remove-Item -LiteralPath $rmFile -Force -ErrorAction SilentlyContinue
                    if ($rm) { $rmDate = $d; break }
                }
                if (-not $rm) { throw 'no set on the second copy has a readable manifest, so today''s size cannot be judged; nothing sent, nothing pruned' }
                foreach ($asset in $m.source.assets) {
                    $was = @($rm.source.assets | Where-Object { $_.name -eq $asset.name })[0]
                    if ($was -and $asset.bytes -lt $was.bytes * 0.5) { throw "$($asset.name) is $($asset.bytes) bytes; the second copy's set of $rmDate has $($was.bytes). Nothing sent, nothing pruned" }
                }
            }
            if ($needSend) { Send-SetToLocation $second $todayDir $Today; Log "second copy written and verified on the far disk" }
            $rc = Test-LocationSet $second $Today $null
            if (-not $rc.ok) { throw ("second copy failed verification: " + ($rc.problems -join '; ')) }
            Send-ToolsToLocation $second $toolStage
        } catch { Fail 'second-copy' 40 $_.Exception.Message }
    }

    # ---- prune, only now that every location holds a verified set for today --------------------
    $state.step = 'prune-primary'
    try { $pr = Invoke-LocationPrune $primary $Today ([int]$S.KeepDaily) ([int]$S.KeepMonthly) ([int]$S.MaxDeletesPerRun) }
    catch { Fail 'prune-primary' 50 $_.Exception.Message }
    $state.primary = [ordered]@{ path = $S.Primary; sets = $pr.kept.Count; kept = $pr.kept; deleted = $pr.deleted; deferred = $pr.deferred; damaged = $pr.damaged }
    if ($pr.deleted.Count) { Log "primary: pruned $($pr.deleted -join ', ')" }
    if ($pr.damaged.Count) { $state.warnings += "primary: damaged set(s) left in place and not counted toward retention: $($pr.damaged -join ', ')" }
    if ($pr.deferred.Count) { $state.warnings += "primary: $($pr.deferred.Count) set(s) past retention left for later runs (cap $($S.MaxDeletesPerRun) per run)" }
    $badSets = @(Get-ChildItem -LiteralPath $S.Primary -Directory | Where-Object { $_.Name -like '*.bad-*' } | ForEach-Object Name)
    if ($badSets.Count) { $state.warnings += "sets kept aside after failing verification (never deleted automatically): $($badSets -join ', ')" }
    if ($second) {
        $state.step = 'prune-second-copy'
        try { $sr = Invoke-LocationPrune $second $Today ([int]$S.KeepDaily) ([int]$S.KeepMonthly) ([int]$S.MaxDeletesPerRun) }
        catch { Fail 'prune-second-copy' 50 $_.Exception.Message }
        $state.second_copy = [ordered]@{ kind = $second.kind; path = $second.path; sets = $sr.kept.Count; kept = $sr.kept; deleted = $sr.deleted; deferred = $sr.deferred; damaged = $sr.damaged }
        if ($sr.deleted.Count) { Log "second copy: pruned $($sr.deleted -join ', ')" }
        if ($sr.damaged.Count) { $state.warnings += "second copy: damaged set(s) left in place and not counted toward retention: $($sr.damaged -join ', ')" }
    }
    Remove-Item -LiteralPath $toolStage -Recurse -Force -ErrorAction SilentlyContinue

    $state.result = 'ok'; $state.step = 'done'; $state.exit_code = 0; $state.message = ''
    if (-not $second) { $state.result = 'ok-no-second-copy' }
    # Damage in an older set is not today's failure, but exit 0 would show it as success in Task Scheduler.
    if ($pr.damaged.Count -or ($second -and $sr.damaged.Count)) {
        $state.result = 'ok-damaged-older-set'; $state.exit_code = 45
        $state.message = "today's copy is good; an older set is damaged. If the other location holds the same date intact, copy that folder over the damaged one"
    }
    Write-Status
    Log "DONE $($state.result)$(if ($state.warnings.Count) { ' with ' + $state.warnings.Count + ' warning(s)' })"
    $lock.Dispose()
    exit $state.exit_code
} catch {
    Fail $state.step 99 ("unexpected: " + $_.Exception.Message)
}
