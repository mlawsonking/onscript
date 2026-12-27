# Test-DailyBackup.ps1: offline tests for the daily encrypted copy (retention, build, verify,
# corruption detection, failed runs, re-runs, clock, second copy over a fake SSH, restore).
# No network, no real copies: everything happens under a fresh temp folder that is deleted at the end.
# Uses a throwaway key and 1,000 PBKDF2 iterations for speed (production: 600,000).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File Test-DailyBackup.ps1      exit 0 = all passed
#   ... -Quick    21 simulated days instead of 45 and no fake-SSH section (minutes, not a quarter hour)
param([string]$Work, [switch]$Quick)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$jobDir = Split-Path -Parent $here
Import-Module (Join-Path $jobDir 'OnScriptBackup.psm1') -Force
$isWin = ($env:OS -eq 'Windows_NT')
$hostExe = (Get-Process -Id $PID).Path

if (-not $Work) { $Work = Join-Path ([IO.Path]::GetTempPath()) ("onscript-backup-tests-" + [guid]::NewGuid().ToString('N')) }
New-Item -ItemType Directory -Force -Path $Work | Out-Null
$script:passed = 0; $script:failed = 0
function Check([bool]$cond, [string]$what) {
    if ($cond) { $script:passed++; Write-Output "  PASS $what" } else { $script:failed++; Write-Output "  FAIL $what" }
}
function Same($a, $b) { (@($a) -join ',') -eq (@($b) -join ',') }
function Days([string]$from, [int]$n, [int]$step = 1) {
    $d = [datetime]::ParseExact($from, 'yyyy-MM-dd', $null)
    @(for ($i = 0; $i -lt $n; $i++) { $d.AddDays($i * $step).ToString('yyyy-MM-dd') })
}
$key = Join-Path $Work 'throwaway.key'
[IO.File]::WriteAllText($key, (New-RandomPassphrase) + "`n")
$pass = Read-Passphrase $key
$key2 = Join-Path $Work 'other.key'
[IO.File]::WriteAllText($key2, (New-RandomPassphrase) + "`n")
$ITER = 1000

# A small fake release: two assets with their sidecars, contents varying by a seed.
function New-FakeRelease([string]$dir, [string]$seed) {
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    foreach ($a in 'raw.tar.gz', 'state.tar.gz') {
        $bytes = New-Object byte[] (70000 + $seed.Length * 13)
        (New-Object System.Random ($seed.GetHashCode() -bxor $a.Length)).NextBytes($bytes)
        [IO.File]::WriteAllBytes((Join-Path $dir $a), $bytes)
        Write-Utf8File (Join-Path $dir "$a.sha256") ("{0}  {1}`n" -f (Get-Sha256Hex (Join-Path $dir $a)), $a)
    }
}

Write-Output "== retention =="
$r = Get-RetentionPlan -Dates (Days '2026-11-01' 50)               # 2026-11-01 .. 2026-12-20
Check (Same $r.keep (@(Days '2026-12-07' 14) + '2026-11-30' | Sort-Object -Descending)) '50 consecutive days: newest 14 (12-07..12-20) plus November month-end 2026-11-30 kept'
Check ($r.prune.Count -eq 35) '50 consecutive days: the other 35 pruned'
$r = Get-RetentionPlan -Dates (Days '2026-11-01' 40)               # 2026-11-01 .. 2026-12-10
Check (($r.keep.Count -eq 14) -and $r.reasons['2026-11-30'] -eq 'daily+monthly') '40 days: the November month-end falls inside the daily window, so 14 kept, not 15'
$two = Days '2025-01-01' 730                                         # through 2026-12-31
$r = Get-RetentionPlan -Dates $two
$monthEnds = @('2026-11-30', '2026-10-31', '2026-09-30', '2026-08-31', '2026-07-31', '2026-06-30', '2026-05-31', '2026-04-30', '2026-03-31', '2026-02-28', '2026-01-31')
Check ($r.keep.Count -eq 25) "two years daily: 25 kept (14 daily + 11 earlier month-ends), got $($r.keep.Count)"
Check (@($monthEnds | Where-Object { $r.keep -notcontains $_ }).Count -eq 0) 'two years daily: each of the previous 11 month-ends kept'
Check ($r.keep -notcontains '2025-12-31') 'two years daily: the 13th month back is pruned'
$r = Get-RetentionPlan -Dates (Days '2026-12-30' 3)                 # 12-30, 12-31, 2027-01-01
Check (Same $r.keep @('2027-01-01', '2026-12-31', '2026-12-30')) 'month boundary: nothing pruned with 3 sets'
$r = Get-RetentionPlan -Dates ((Days '2026-12-01' 31) + (Days '2027-01-01' 14))
Check ($r.keep -contains '2026-12-31' -and $r.keep -notcontains '2026-12-30') 'year boundary: 2026-12-31 kept as December month-end once out of the daily window'
Check ($r.reasons['2027-01-14'] -eq 'daily+monthly') 'current month: newest set is both daily and monthly'
$gappy = Days '2026-01-01' 40 9                                     # one set every 9 days
$r = Get-RetentionPlan -Dates $gappy
Check ($r.keep.Count -ge 14 -and (Same ($r.keep | Select-Object -First 14) ($gappy | Sort-Object -Descending | Select-Object -First 14))) 'gaps: the 14 newest sets are kept however far apart'
$r = Get-RetentionPlan -Dates @('2026-02-30', 'foo', '2026-12-01.bad-120000', '', '2026-12-01', '2026-12-01')
Check ((Same $r.keep @('2026-12-01')) -and $r.prune.Count -eq 0) 'invalid, duplicate and aside names are never kept or pruned'
$r = Get-RetentionPlan -Dates (Days '2026-01-01' 5) -KeepDaily 2 -KeepMonthly 1
Check ((Same $r.keep @('2026-01-05', '2026-01-04')) -and $r.prune.Count -eq 3) 'small limits behave the same way'

Write-Output "== one set: build, verify, corruption =="
$rel = Join-Path $Work 'rel-a'; New-FakeRelease $rel 'a'
$base = Join-Path $Work 'sets'; New-Item -ItemType Directory -Force -Path $base | Out-Null
New-BackupSet -SourceDir $rel -SetDir (Join-Path $base '2026-12-20') -Date '2026-12-20' -Passphrase $pass -Iterations $ITER | Out-Null
$good = Join-Path $base '2026-12-20'
Check ((Test-BackupCopy -SetDir $good -Passphrase $pass).ok) 'fresh set passes the full check'
Check ((Test-BackupCopy -SetDir $good).ok) 'fresh set passes the keyless check'
$wk = Test-BackupCopy -SetDir $good -Passphrase (Read-Passphrase $key2)
Check ((-not $wk.ok) -and ($wk.problems -join ' ') -match 'WRONG KEY') 'a different key is reported as WRONG KEY, not as corruption'

function New-Case([string]$name) { $d = Join-Path $base "case-$name\2026-12-20"; New-Item -ItemType Directory -Force -Path $d | Out-Null; Copy-Item (Join-Path $good '*') $d; $d }
function Flip([string]$file, [long]$offset) { $fs = [IO.File]::Open($file, 'Open', 'ReadWrite'); try { $fs.Position = $offset; $b = $fs.ReadByte(); $fs.Position = $offset; $fs.WriteByte($b -bxor 0x01) } finally { $fs.Dispose() } }

$c = New-Case 'flip'; Flip (Join-Path $c 'raw.tar.gz.enc') 40000
$v = Test-BackupCopy -SetDir $c; Check ((-not $v.ok) -and ($v.problems -join ' ') -match 'checksum mismatch: raw.tar.gz.enc') 'one flipped byte: keyless check catches it'
$c = New-Case 'trunc'; $fs = [IO.File]::Open((Join-Path $c 'state.tar.gz.enc'), 'Open', 'ReadWrite'); $fs.SetLength($fs.Length - 1000); $fs.Dispose()
$v = Test-BackupCopy -SetDir $c; Check ((-not $v.ok) -and ($v.problems -join ' ') -match 'checksum mismatch: state.tar.gz.enc') 'truncated file: caught'
$c = New-Case 'missing'; Remove-Item (Join-Path $c 'raw.tar.gz.enc')
$v = Test-BackupCopy -SetDir $c; Check ((-not $v.ok) -and ($v.problems -join ' ') -match 'missing file: raw.tar.gz.enc') 'missing file: caught'
$c = New-Case 'nosums'; Remove-Item (Join-Path $c 'SHA256SUMS')
Check (-not (Test-BackupCopy -SetDir $c).ok) 'missing SHA256SUMS: caught'
# A second, different day's set, to swap pieces between days.
$rel2 = Join-Path $Work 'rel-b'; New-FakeRelease $rel2 'bb'
New-BackupSet -SourceDir $rel2 -SetDir (Join-Path $base '2026-12-21') -Date '2026-12-21' -Passphrase $pass -Iterations $ITER | Out-Null
$c = New-Case 'swapsums'; Copy-Item (Join-Path $base '2026-12-21\SHA256SUMS') $c -Force
$v = Test-BackupCopy -SetDir $c; Check ((-not $v.ok) -and ($v.problems -join ' ') -match 'checksum mismatch') "swapped checksum file (another day's SHA256SUMS): caught"
$c = New-Case 'swapday'; Remove-Item (Join-Path $c '*'); Copy-Item (Join-Path $base '2026-12-21\*') $c
$v = Test-BackupCopy -SetDir $c; Check ((-not $v.ok) -and ($v.problems -join ' ') -match 'dated 2026-12-21, folder is 2026-12-20') "a whole set from another day under this day's name: caught"
$c = New-Case 'extra'; Set-Content (Join-Path $c 'notes.txt') 'x'
Check (-not (Test-BackupCopy -SetDir $c).ok) 'an unexpected extra file: caught'
# Forgery: change ciphertext AND recompute every checksum so the keyless check passes.
$c = New-Case 'forged'; Flip (Join-Path $c 'raw.tar.gz.enc') 40000
$m = [IO.File]::ReadAllText((Join-Path $c 'MANIFEST.json')) | ConvertFrom-Json
foreach ($f in $m.files) { if ($f.name -eq 'raw.tar.gz.enc') { $f.sha256 = Get-Sha256Hex (Join-Path $c 'raw.tar.gz.enc') } }
Write-Utf8File (Join-Path $c 'MANIFEST.json') (($m | ConvertTo-Json -Depth 6) + "`n"); Write-Sha256Sums $c
Check ((Test-BackupCopy -SetDir $c).ok) 'forged checksums fool the keyless check (expected: that is why the full check exists)'
$v = Test-BackupCopy -SetDir $c -Passphrase $pass
Check ((-not $v.ok) -and ($v.problems -join ' ') -match 'does not match its encrypted copy') 'forged manifest + checksums: the full check catches it'
$c = New-Case 'forged2'; Flip (Join-Path $c 'raw.tar.gz.enc') 40000; Write-Sha256Sums $c
$m = [IO.File]::ReadAllText((Join-Path $base '2026-12-20\MANIFEST.json'))
Check (-not (Test-BackupCopy -SetDir $c).ok) 'recomputed SHA256SUMS alone disagrees with MANIFEST.json: keyless check catches it'
$c = New-Case 'lastblock'; $p = Join-Path $c 'state.tar.gz.enc'; Flip $p ((Get-Item $p).Length - 3); Write-Sha256Sums $c
$m = [IO.File]::ReadAllText((Join-Path $c 'MANIFEST.json')) | ConvertFrom-Json
foreach ($f in $m.files) { if ($f.name -eq 'state.tar.gz.enc') { $f.sha256 = Get-Sha256Hex $p } }
Write-Utf8File (Join-Path $c 'MANIFEST.json') (($m | ConvertTo-Json -Depth 6) + "`n"); Write-Sha256Sums $c
Check (-not (Test-BackupCopy -SetDir $c -Passphrase $pass).ok) 'damage in the final cipher block with forged checksums: full check catches it'
$bad = $false; try { New-BackupSet -SourceDir $rel -SetDir (Join-Path $base '2026-12-20') -Date '2026-12-20' -Passphrase $pass -Iterations $ITER | Out-Null } catch { $bad = $true }
Check $bad 'building over an existing set is refused'
$rx = Join-Path $Work 'rel-x'; New-FakeRelease $rx 'x'; Write-Utf8File (Join-Path $rx 'raw.tar.gz.sha256') ("{0}  raw.tar.gz`n" -f ('0' * 64))
$bad = $false; try { New-BackupSet -SourceDir $rx -SetDir (Join-Path $base '2026-12-22') -Date '2026-12-22' -Passphrase $pass -Iterations $ITER | Out-Null } catch { $bad = ($_.Exception.Message -match 'SOURCE_HASH_MISMATCH') }
Check ($bad -and -not (Test-Path (Join-Path $base '2026-12-22'))) 'an asset that disagrees with its published sidecar is never stored'

Write-Output "== restore =="
$out = Join-Path $Work 'restored'
$res = Restore-BackupSet -SetDir $good -OutDir $out -Passphrase $pass
Check ((Get-Sha256Hex (Join-Path $out 'raw.tar.gz')) -eq (Get-Sha256Hex (Join-Path $rel 'raw.tar.gz')) -and (Get-Sha256Hex (Join-Path $out 'state.tar.gz')) -eq (Get-Sha256Hex (Join-Path $rel 'state.tar.gz'))) 'restore reproduces the source bytes'
$bad = $false; try { Restore-BackupSet -SetDir (Join-Path $base 'case-flip\2026-12-20') -OutDir (Join-Path $Work 'r2') -Passphrase $pass | Out-Null } catch { $bad = $true }
Check ($bad -and -not (Test-Path (Join-Path $Work 'r2\raw.tar.gz'))) 'restore refuses a damaged set before writing anything'

Write-Output "== the job: 45 days, re-runs, failures, clock, second copy =="
function New-Job([string]$name, [hashtable]$extra) {
    $root = Join-Path $Work "job-$name"
    $s = [ordered]@{ Primary = (Join-Path $root 'primary'); KeyFile = $key; SourceDir = (Join-Path $root 'release')
                     SecondCopy = [ordered]@{ kind = 'local'; host = ''; path = (Join-Path $root 'second') }
                     DownloadAttempts = 2; RetryDelaySeconds = 0; Iterations = $ITER; MaxDeletesPerRun = 5 }
    if ($extra) { foreach ($k in $extra.Keys) { $s[$k] = $extra[$k] } }
    New-Item -ItemType Directory -Force -Path $root | Out-Null
    New-FakeRelease $s.SourceDir 'day0'
    Write-Utf8File (Join-Path $root 'settings.json') ($s | ConvertTo-Json -Depth 4)
    return @{ root = $root; settings = (Join-Path $root 'settings.json'); s = $s }
}
function Run-Job($j, [string]$today) {
    $null = & $hostExe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $jobDir 'Invoke-DailyBackup.ps1') -SettingsFile $j.settings -Today $today
    $code = $LASTEXITCODE
    $st = $null; $sp = Join-Path $j.s.Primary 'STATUS.json'
    if (Test-Path $sp) { $st = [IO.File]::ReadAllText($sp) | ConvertFrom-Json }
    return @{ code = $code; status = $st }
}
function Sets([string]$p) { if (Test-Path $p) { @(Get-ChildItem $p -Directory | Where-Object { Test-IsoDate $_.Name } | ForEach-Object Name | Sort-Object) } else { @() } }

$j = New-Job 'long' $null
$days = Days '2026-11-20' 45                       # 2026-11-20 .. 2027-01-03
if ($Quick) { $days = Days '2026-12-14' 21 }        # 2026-12-14 .. 2027-01-03, still crosses a year
$allOk = $true; $i = 0
foreach ($d in $days) {
    if ($i % 2 -eq 0) { New-FakeRelease $j.s.SourceDir "day$i" }   # the release changes every other day
    $r = Run-Job $j $d
    if ($r.code -ne 0 -or $r.status.result -ne 'ok') { $allOk = $false; Write-Output "    run $d -> $($r.code) $($r.status.message)" }
    $i++
}
Check $allOk "$($days.Count) daily runs all exit 0 with result ok"
$want = (Get-RetentionPlan -Dates $days).keep | Sort-Object
Check (Same (Sets $j.s.Primary) $want) "primary holds exactly the retention set ($((Sets $j.s.Primary).Count) sets)"
Check (Same (Sets $j.s.SecondCopy.path) $want) 'second copy holds exactly the retention set'
Check (($Quick -or (Sets $j.s.Primary) -contains '2026-11-30') -and (Sets $j.s.Primary) -contains '2026-12-31') 'month-ends survive (2026-11-30 outside the daily window in the full run; 2026-12-31)'
$allVerify = $true
foreach ($d in (Sets $j.s.SecondCopy.path)) { if (-not (Test-BackupCopy -SetDir (Join-Path $j.s.SecondCopy.path $d) -Passphrase $pass).ok) { $allVerify = $false } }
Check $allVerify 'every set on the second copy passes the full check'
Check (Test-Path (Join-Path $j.s.SecondCopy.path '_restore-tools\Restore-OnScriptBackup.ps1')) 'restore tools travel with the second copy'

$before = (Get-Item (Join-Path $j.s.Primary '2027-01-03\SHA256SUMS')).LastWriteTimeUtc
$r = Run-Job $j '2027-01-03'
Check ($r.code -eq 0 -and $r.status.source.made_this_run -eq $false -and (Get-Item (Join-Path $j.s.Primary '2027-01-03\SHA256SUMS')).LastWriteTimeUtc -eq $before) 'a second run on the same day re-verifies and does not replace the set'

$n0 = Sets $j.s.Primary; $s0 = Sets $j.s.SecondCopy.path
Write-Utf8File (Join-Path $j.s.SourceDir 'state.tar.gz.sha256') ("{0}  state.tar.gz`n" -f ('f' * 64))
$r = Run-Job $j '2027-01-04'
Check ($r.code -eq 21 -and $r.status.result -eq 'failed' -and $r.status.step -eq 'source-hash') 'a release that disagrees with its own sidecar: exit 21, STATUS failed at source-hash'
Check ((Same (Sets $j.s.Primary) $n0) -and (Same (Sets $j.s.SecondCopy.path) $s0)) 'the failed run made no set and pruned nothing, at either location'
Check (-not (Test-Path (Join-Path $j.s.Primary '2027-01-04'))) 'no dated folder for the failed day'
New-FakeRelease $j.s.SourceDir 'recovered'
Remove-Item (Join-Path $j.s.SourceDir 'raw.tar.gz')
$r = Run-Job $j '2027-01-04'
Check ($r.code -eq 20 -and $r.status.step -eq 'download' -and (Same (Sets $j.s.Primary) $n0)) 'a failed download: exit 20, STATUS failed at download, nothing made or pruned'
New-FakeRelease $j.s.SourceDir 'recovered'
$r = Run-Job $j '2027-01-04'
Check ($r.code -eq 0 -and (Sets $j.s.Primary) -contains '2027-01-04') 'the next good run recovers'

$nb = Sets $j.s.Primary; $sb = Sets $j.s.SecondCopy.path
foreach ($a in 'raw.tar.gz', 'state.tar.gz') {
    [IO.File]::WriteAllBytes((Join-Path $j.s.SourceDir $a), (New-Object byte[] 10))
    Write-Utf8File (Join-Path $j.s.SourceDir "$a.sha256") ("{0}  {1}`n" -f (Get-Sha256Hex (Join-Path $j.s.SourceDir $a)), $a)
}
$r = Run-Job $j '2027-01-05'
Check ($r.code -eq 22 -and $r.status.step -eq 'source-size' -and (Same (Sets $j.s.Primary) $nb) -and (Same (Sets $j.s.SecondCopy.path) $sb)) 'a release shrunk to 10 bytes with matching sidecars: exit 22, nothing stored or pruned'
$last = Join-Path $j.s.Primary $nb[-1]
$aside = Join-Path $Work 'aside'; New-Item -ItemType Directory -Force $aside | Out-Null
Get-ChildItem -LiteralPath $last -Filter '*.enc' | Move-Item -Destination $aside
$r = Run-Job $j '2027-01-05'
Check ($r.code -eq 22 -and (Same (Sets $j.s.Primary) $nb)) 'the same shrunken release is refused when the newest set has lost its files'
Get-ChildItem -LiteralPath $aside | Move-Item -Destination $last
New-FakeRelease $j.s.SourceDir 'recovered'

$n1 = Sets $j.s.Primary; $s1 = Sets $j.s.SecondCopy.path
$r = Run-Job $j '2027-01-02'
Check ($r.code -eq 11 -and $r.status.step -eq 'clock' -and (Same (Sets $j.s.Primary) $n1) -and (Same (Sets $j.s.SecondCopy.path) $s1)) 'clock behind the newest set: exit 11, nothing written or pruned at either location'

Flip (Join-Path $j.s.Primary '2027-01-04\raw.tar.gz.enc') 100
$r = Run-Job $j '2027-01-04'
$aside = @(Get-ChildItem $j.s.Primary -Directory | Where-Object Name -like '2027-01-04.bad-*')
Check ($r.code -eq 0 -and $aside.Count -eq 1 -and (Test-BackupCopy -SetDir (Join-Path $j.s.Primary '2027-01-04') -Passphrase $pass).ok) "a damaged set for today is kept aside and rebuilt"
Check (@($r.status.warnings | Where-Object { $_ -match 'kept aside' }).Count -ge 1) 'the aside set is reported in STATUS warnings'

$j2 = New-Job 'stale' $null
foreach ($d in (Days '2026-12-01' 5)) { $r = Run-Job $j2 $d }
Check (@($r.status.warnings | Where-Object { $_ -match 'has not changed for 4 consecutive' }).Count -eq 1) 'an unchanged release for 4 sets raises the stale-source warning'

$j3 = New-Job 'nokey' @{ KeyFile = (Join-Path $Work 'no-such.key') }
$r = Run-Job $j3 '2026-12-01'
Check ($r.code -eq 10 -and $r.status.step -eq 'key' -and (Sets $j3.s.Primary).Count -eq 0) 'missing key: exit 10, STATUS failed at key, nothing written'

$j4 = New-Job 'badsecond' $null
Run-Job $j4 '2026-12-01' | Out-Null
$secondPath = $j4.s.SecondCopy.path
Remove-Item $secondPath -Recurse -Force; Set-Content $secondPath 'a file where the folder should be'
$r = Run-Job $j4 '2026-12-02'
Check ($r.code -eq 40 -and $r.status.step -eq 'second-copy' -and (Sets $j4.s.Primary) -contains '2026-12-02') 'second copy unreachable: exit 40, STATUS failed, primary still made'

# Retention runs only on real sets, so build them (fast: small files, 1,000 iterations).
function Add-Sets([string]$root, [string[]]$dates) {
    foreach ($d in $dates) { $rs = Join-Path $Work "rel-$d"; if (-not (Test-Path $rs)) { New-FakeRelease $rs $d }; New-BackupSet -SourceDir $rs -SetDir (Join-Path $root $d) -Date $d -Passphrase $pass -Iterations $ITER | Out-Null }
}
$j5 = New-Job 'cap' @{ MaxDeletesPerRun = 2 }
Add-Sets $j5.s.Primary (Days '2026-10-01' 20)
$r = Run-Job $j5 '2026-10-21'
Check ($r.code -eq 0 -and $r.status.primary.deleted.Count -eq 2 -and $r.status.primary.deferred.Count -gt 0) 'deletions per run are capped and the rest deferred, with a warning'

# Review findings (independent checker, 2026-12-22), each now a test:
$j7 = New-Job 'order' $null
Add-Sets $j7.s.Primary (Days '2026-10-01' 20)
$p0 = Sets $j7.s.Primary
Set-Content $j7.s.SecondCopy.path 'a file where the folder should be'
$r = Run-Job $j7 '2026-10-21'
Check ($r.code -eq 40 -and (Same (Sets $j7.s.Primary) ($p0 + '2026-10-21'))) 'second copy fails: the primary is NOT pruned either (second copy now precedes all pruning)'
$j8 = New-Job 'future' $null
Add-Sets $j8.s.SecondCopy.path (Days '2026-10-01' 18)
Add-Sets $j8.s.SecondCopy.path @('2027-06-01')
$s0 = Sets $j8.s.SecondCopy.path
$r = Run-Job $j8 '2026-10-21'
Check ($r.code -eq 50 -and $r.status.step -eq 'prune-second-copy' -and (Same (Sets $j8.s.SecondCopy.path) (@($s0 + '2026-10-21') | Sort-Object))) 'a future-dated set on the second copy refuses its prune (exit 50) and deletes nothing there'
$j10 = New-Job 'lostprimary' $null
$r = Run-Job $j10 '2026-10-20'
Check ($r.code -eq 0) 'a first run fills both locations'
Remove-Item -LiteralPath $j10.s.Primary -Recurse -Force
foreach ($a in 'raw.tar.gz', 'state.tar.gz') {
    [IO.File]::WriteAllBytes((Join-Path $j10.s.SourceDir $a), (New-Object byte[] 1000))
    Write-Utf8File (Join-Path $j10.s.SourceDir "$a.sha256") ("{0}  {1}`n" -f (Get-Sha256Hex (Join-Path $j10.s.SourceDir $a)), $a)
}
$r = Run-Job $j10 '2026-10-21'
Check ($r.code -eq 40 -and (Same (Sets $j10.s.SecondCopy.path) @('2026-10-20'))) 'primary lost and the release shrunken: exit 40, the second copy keeps its good set and takes nothing'
New-FakeRelease $j10.s.SourceDir 'day0'
Remove-Item -LiteralPath $j10.s.Primary -Recurse -Force
$r = Run-Job $j10 '2026-10-21'
Check ($r.code -eq 0 -and (Sets $j10.s.SecondCopy.path).Count -eq 2) 'primary lost and the release whole: the run succeeds'
$j9 = New-Job 'damaged' @{ MaxDeletesPerRun = 20 }
Add-Sets $j9.s.Primary (Days '2026-10-01' 20)
Flip (Join-Path $j9.s.Primary '2026-10-20\raw.tar.gz.enc') 77
$r = Run-Job $j9 '2026-10-21'
$kept = Sets $j9.s.Primary
Check ($r.code -eq 45 -and $r.status.result -eq 'ok-damaged-older-set' -and $kept -contains '2026-10-21' -and $kept -contains '2026-10-20' -and $kept -contains '2026-10-07' -and $kept -notcontains '2026-10-06' -and $kept.Count -eq 15) 'a damaged older set is left in place, not counted: one more good set is kept in its stead, and the run does not exit 0'
Check (@($r.status.warnings | Where-Object { $_ -match 'damaged set\(s\) left in place.*2026-10-20' }).Count -eq 1) 'the damaged set is reported in STATUS warnings'

if ($isWin) {
    Write-Output "== the installer's SSH check =="
    $noisy = Join-Path $Work 'noisy.cmd'; $silent = Join-Path $Work 'silent.cmd'
    Write-Utf8File $noisy "@echo off`r`necho . : File Microsoft.PowerShell_profile.ps1 cannot be loaded 1>&2`r`necho onscript-ssh-ok`r`n"
    Write-Utf8File $silent "@echo off`r`necho Permission denied 1>&2`r`nexit /b 255`r`n"
    $was = $global:ErrorActionPreference; $global:ErrorActionPreference = 'Stop'
    try {
        Set-BackupTransportTools $noisy 'scp.exe'
        Check (Test-SshReachable 'fakehost') 'a warning before the answer does not read as a failed connection'
        $said = @(Invoke-RemotePowerShell 'fakehost' 'ignored')
        Check ($said.Count -eq 1 -and $said[0] -eq 'onscript-ssh-ok') 'nor does it stop the daily job, which reads only the answer'
        Set-BackupTransportTools $silent 'scp.exe'
        Check (-not (Test-SshReachable 'fakehost')) 'a refused connection still stops the install'
    } finally { $global:ErrorActionPreference = $was; Set-BackupTransportTools 'ssh.exe' 'scp.exe' }
}

if ($isWin -and -not $Quick) {
    Write-Output "== second copy over (fake) SSH =="
    # The fake ssh runs the very command the media server would run, locally; the fake scp strips
    # the "host:" prefix. This exercises the remote command construction, quoting and parsing.
    $fake = Join-Path $Work 'fakessh'; New-Item -ItemType Directory -Force $fake | Out-Null
    Write-Utf8File (Join-Path $fake 'ssh.ps1') @"
`$cmd = `$args[-1]
if (`$cmd -notmatch '^powershell -NoProfile -NonInteractive -EncodedCommand (\S+)$') { Write-Output "unexpected remote command"; exit 9 }
& '$hostExe' -NoProfile -NonInteractive -EncodedCommand `$Matches[1]
exit `$LASTEXITCODE
"@
    Write-Utf8File (Join-Path $fake 'scp.ps1') @"
`$src = `$args[-2]; `$dst = `$args[-1]
`$src = `$src -replace '^fakehost:', ''; `$dst = `$dst -replace '^fakehost:', ''
Copy-Item -LiteralPath (`$src -replace '/', '\') -Destination (`$dst -replace '/', '\') -Force
exit 0
"@
    $j6 = New-Job 'ssh' @{ SshExe = (Join-Path $fake 'ssh.ps1'); ScpExe = (Join-Path $fake 'scp.ps1') }
    $j6.s.SecondCopy = [ordered]@{ kind = 'ssh'; host = 'fakehost'; path = (Join-Path $j6.root 'remote') }
    Write-Utf8File $j6.settings ($j6.s | ConvertTo-Json -Depth 4)
    $ok = $true
    foreach ($d in (Days '2026-12-01' 18)) { New-FakeRelease $j6.s.SourceDir $d; $r = Run-Job $j6 $d; if ($r.code -ne 0) { $ok = $false; Write-Output "    $d -> $($r.code) $($r.status.message)" } }
    Check $ok '18 runs with an SSH second copy all succeed'
    Check (Same (Sets $j6.s.SecondCopy.path) ((Get-RetentionPlan -Dates (Days '2026-12-01' 18)).keep | Sort-Object)) 'remote retention applied over SSH'
    Check (Test-Path (Join-Path $j6.s.SecondCopy.path '_restore-tools\OnScriptBackup.psm1')) 'restore tools sent over SSH'
    Flip (Join-Path $j6.s.SecondCopy.path '2026-12-18\state.tar.gz.enc') 500
    Set-BackupTransportTools (Join-Path $fake 'ssh.ps1') (Join-Path $fake 'scp.ps1')
    $rc = Test-LocationSet @{ kind = 'ssh'; host = 'fakehost'; path = $j6.s.SecondCopy.path } '2026-12-18' $null
    Check ((-not $rc.ok) -and ($rc.problems -join ' ') -match 'checksum mismatch in remote set: state.tar.gz.enc') 'a flipped byte on the remote disk is caught by the remote hash check'
    $r = Run-Job $j6 '2026-12-18'
    Check ($r.code -eq 0 -and (Test-BackupCopy -SetDir (Join-Path $j6.s.SecondCopy.path '2026-12-18') -Passphrase $pass).ok) 'the next run notices the damaged remote set and resends it'
} else { Write-Output "  SKIP fake-SSH transport tests (Windows only, and not in -Quick)" }

Write-Output ""
Write-Output "$script:passed passed, $script:failed failed"
if (-not $PSBoundParameters.ContainsKey('Work')) { Remove-Item -LiteralPath $Work -Recurse -Force -ErrorAction SilentlyContinue }
if ($script:failed) { exit 1 } else { exit 0 }
