# OnScriptBackup.psm1: daily, dated, encrypted, checksummed copies of the public `data-latest`
# release, kept 14 daily + 12 monthly, with a second copy on another machine.
#
# Audit C (2026-12-22). Everything here runs on stock Windows PowerShell 5.1 (and PowerShell 7):
# no gpg, no openssl, no 7-Zip, no Python. The same module is copied next to every backup set, so a
# clean computer restores with nothing but a backup folder and the key file.
#
# ENCRYPTION FORMAT. Each file is written in the OpenSSL `enc` format, so a computer with openssl
# (macOS, Linux, Git for Windows) can decrypt it without this module:
#     openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 -pass file:KEYFILE -in X.enc -out X
# Layout: "Salted__" + 8-byte salt + AES-256-CBC(PKCS7) ciphertext; key and IV are the first 48 bytes
# of PBKDF2-HMAC-SHA256(passphrase, salt, 600000). CBC has no built-in authentication, so integrity
# comes from the checksums below, and authenticity from MANIFEST.json.enc (see Test-BackupCopy).
#
# A BACKUP SET is one folder named YYYY-MM-DD holding exactly:
#     raw.tar.gz.enc, state.tar.gz.enc   the two release assets, encrypted
#     MANIFEST.json                      date, source hashes (plaintext and published), key id
#     MANIFEST.json.enc                  the same manifest, encrypted: proves the key holder wrote it
#     SHA256SUMS                         coreutils format over the four files above (sha256sum -c)
#
# No secret ever reaches a log, a status file or the console: the passphrase is read from a file
# and only a one-way key id (HMAC of a fixed label) is recorded.

Set-StrictMode -Version 2.0

$script:Format = 'onscript-daily-backup/1'
$script:Iterations = 600000
$script:Assets = @('raw.tar.gz', 'state.tar.gz')
$script:SetFiles = @('raw.tar.gz.enc', 'state.tar.gz.enc', 'MANIFEST.json', 'MANIFEST.json.enc')
$script:Utf8 = New-Object System.Text.UTF8Encoding($false)
$script:DatePattern = '^\d{4}-\d{2}-\d{2}$'
$script:CheckedOk = @()

# ----------------------------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------------------------
function Get-Sha256Hex([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Get-BytesSha256Hex([byte[]]$Bytes) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { ([System.BitConverter]::ToString($sha.ComputeHash($Bytes)) -replace '-', '').ToLowerInvariant() }
    finally { $sha.Dispose() }
}

function Write-Utf8File([string]$Path, [string]$Text) {
    [System.IO.File]::WriteAllText($Path, $Text, $script:Utf8)
}

function Test-IsoDate([string]$Name) {
    if ($Name -notmatch $script:DatePattern) { return $false }
    $d = [datetime]::MinValue
    return [datetime]::TryParseExact($Name, 'yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture,
        [Globalization.DateTimeStyles]::None, [ref]$d)
}

function Read-Passphrase([string]$KeyFile) {
    # OpenSSL `-pass file:` semantics: the first line, without its line ending.
    if (-not (Test-Path -LiteralPath $KeyFile -PathType Leaf)) {
        throw "key file not found at the configured location (its value is never printed)"
    }
    $first = (Get-Content -LiteralPath $KeyFile -TotalCount 1)
    if ($null -eq $first -or $first.Trim().Length -lt 32) {
        throw "key file is empty or shorter than 32 characters"
    }
    return [string]$first
}

function Get-KeyId([string]$Passphrase) {
    # One-way identifier so a restore can say "wrong key" instead of "corrupt". 64 bits of an HMAC
    # over a fixed label: reveals nothing usable about the passphrase.
    $h = New-Object System.Security.Cryptography.HMACSHA256 (, $script:Utf8.GetBytes($Passphrase))
    try {
        $mac = $h.ComputeHash($script:Utf8.GetBytes('onscript-daily-backup key id v1'))
        return ([System.BitConverter]::ToString($mac, 0, 8) -replace '-', '').ToLowerInvariant()
    } finally { $h.Dispose() }
}

function New-RandomPassphrase {
    $b = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($b) } finally { $rng.Dispose() }
    return [Convert]::ToBase64String($b)
}

# ----------------------------------------------------------------------------------------------
# OpenSSL-compatible encryption
# ----------------------------------------------------------------------------------------------
function New-AesForSalt([string]$Passphrase, [byte[]]$Salt, [int]$Iterations) {
    $kdf = [System.Security.Cryptography.Rfc2898DeriveBytes]::new(
        $script:Utf8.GetBytes($Passphrase), $Salt, $Iterations,
        [System.Security.Cryptography.HashAlgorithmName]::SHA256)
    try { $km = $kdf.GetBytes(48) } finally { $kdf.Dispose() }
    $aes = [System.Security.Cryptography.Aes]::Create()
    $aes.Mode = [System.Security.Cryptography.CipherMode]::CBC
    $aes.Padding = [System.Security.Cryptography.PaddingMode]::PKCS7
    $aes.KeySize = 256
    $key = New-Object byte[] 32; $iv = New-Object byte[] 16
    [Array]::Copy($km, 0, $key, 0, 32); [Array]::Copy($km, 32, $iv, 0, 16)
    $aes.Key = $key; $aes.IV = $iv
    return $aes
}

function Protect-BackupFile {
    param([Parameter(Mandatory)][string]$InFile, [Parameter(Mandatory)][string]$OutFile,
          [Parameter(Mandatory)][string]$Passphrase, [int]$Iterations = $script:Iterations)
    $salt = New-Object byte[] 8
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($salt) } finally { $rng.Dispose() }
    $aes = New-AesForSalt $Passphrase $salt $Iterations
    $in = [System.IO.File]::OpenRead($InFile)
    $out = [System.IO.File]::Create($OutFile)
    try {
        $magic = [System.Text.Encoding]::ASCII.GetBytes('Salted__')
        $out.Write($magic, 0, 8); $out.Write($salt, 0, 8)
        $cs = New-Object System.Security.Cryptography.CryptoStream($out, $aes.CreateEncryptor(),
            [System.Security.Cryptography.CryptoStreamMode]::Write)
        $in.CopyTo($cs, 1048576)
        $cs.FlushFinalBlock()
        $cs.Dispose()
    } finally { $in.Dispose(); $out.Dispose(); $aes.Dispose() }
}

function Open-DecryptStream([string]$InFile, [string]$Passphrase, [int]$Iterations) {
    $in = [System.IO.File]::OpenRead($InFile)
    $hdr = New-Object byte[] 16
    if ($in.Read($hdr, 0, 16) -ne 16 -or [System.Text.Encoding]::ASCII.GetString($hdr, 0, 8) -ne 'Salted__') {
        $in.Dispose(); throw "$([IO.Path]::GetFileName($InFile)): not an OpenSSL salted file"
    }
    $salt = New-Object byte[] 8; [Array]::Copy($hdr, 8, $salt, 0, 8)
    $aes = New-AesForSalt $Passphrase $salt $Iterations
    $cs = New-Object System.Security.Cryptography.CryptoStream($in, $aes.CreateDecryptor(),
        [System.Security.Cryptography.CryptoStreamMode]::Read)
    return @{ Stream = $cs; Aes = $aes; Inner = $in }
}

function Unprotect-BackupFile {
    # Decrypt to OutFile, or (no OutFile) only hash the plaintext. Returns the plaintext SHA-256.
    # A wrong key or a damaged final block throws (bad padding); a damaged middle block decrypts to
    # garbage, which the plaintext hash comparison catches.
    param([Parameter(Mandatory)][string]$InFile, [string]$OutFile,
          [Parameter(Mandatory)][string]$Passphrase, [int]$Iterations = $script:Iterations)
    $d = Open-DecryptStream $InFile $Passphrase $Iterations
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $sink = $null
    try {
        if ($OutFile) { $sink = [System.IO.File]::Create($OutFile) } else { $sink = [System.IO.Stream]::Null }
        $hs = New-Object System.Security.Cryptography.CryptoStream($sink, $sha,
            [System.Security.Cryptography.CryptoStreamMode]::Write)
        try { $d.Stream.CopyTo($hs, 1048576); $hs.FlushFinalBlock() }
        catch { throw "$([IO.Path]::GetFileName($InFile)): decryption failed (wrong key or damaged file): $($_.Exception.InnerException.Message)$($_.Exception.Message)" }
        return ([System.BitConverter]::ToString($sha.Hash) -replace '-', '').ToLowerInvariant()
    } finally {
        if ($OutFile -and $sink) { $sink.Dispose() }
        $d.Stream.Dispose(); $d.Inner.Dispose(); $d.Aes.Dispose(); $sha.Dispose()
    }
}

function Unprotect-BackupBytes([string]$InFile, [string]$Passphrase, [int]$Iterations = $script:Iterations) {
    $d = Open-DecryptStream $InFile $Passphrase $Iterations
    $ms = New-Object System.IO.MemoryStream
    try { $d.Stream.CopyTo($ms); return , $ms.ToArray() }
    catch { throw "$([IO.Path]::GetFileName($InFile)): decryption failed (wrong key or damaged file)" }
    finally { $d.Stream.Dispose(); $d.Inner.Dispose(); $d.Aes.Dispose(); $ms.Dispose() }
}

# ----------------------------------------------------------------------------------------------
# Building and verifying one backup set
# ----------------------------------------------------------------------------------------------
function Read-PublishedSha256([string]$SidecarPath) {
    $t = [System.IO.File]::ReadAllText($SidecarPath).Trim()
    $h = ($t -split '\s+')[0].ToLowerInvariant()
    if ($h -notmatch '^[0-9a-f]{64}$') { throw "$([IO.Path]::GetFileName($SidecarPath)) is not a SHA-256 sidecar" }
    return $h
}

function New-BackupSet {
    <# Encrypt the two release assets found in SourceDir into SetDir (which must not exist), write
       MANIFEST.json, MANIFEST.json.enc and SHA256SUMS. Refuses unless each asset matches its
       published .sha256 sidecar: a half-republished release is never stored as a copy. #>
    param([Parameter(Mandatory)][string]$SourceDir, [Parameter(Mandatory)][string]$SetDir,
          [Parameter(Mandatory)][string]$Date, [Parameter(Mandatory)][string]$Passphrase,
          [string]$SourceUrl = '', [string]$CreatedUtc = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'),
          [int]$Iterations = $script:Iterations)
    if (-not (Test-IsoDate $Date)) { throw "bad date '$Date'" }
    if (Test-Path -LiteralPath $SetDir) { throw "set folder already exists: $SetDir" }
    $assets = @()
    foreach ($a in $script:Assets) {
        $p = Join-Path $SourceDir $a
        $published = Read-PublishedSha256 (Join-Path $SourceDir "$a.sha256")
        $have = Get-Sha256Hex $p
        if ($have -ne $published) { throw "SOURCE_HASH_MISMATCH: $a is $have, its published sidecar says $published" }
        $assets += [ordered]@{ name = $a; bytes = (Get-Item -LiteralPath $p).Length; sha256 = $have; published_sha256 = $published }
    }
    New-Item -ItemType Directory -Path $SetDir | Out-Null
    $files = @()
    foreach ($a in $script:Assets) {
        $enc = Join-Path $SetDir "$a.enc"
        Protect-BackupFile -InFile (Join-Path $SourceDir $a) -OutFile $enc -Passphrase $Passphrase -Iterations $Iterations
        $files += [ordered]@{ name = "$a.enc"; plaintext = $a; bytes = (Get-Item -LiteralPath $enc).Length; sha256 = (Get-Sha256Hex $enc) }
    }
    $manifest = [ordered]@{
        format = $script:Format
        date = $Date
        created_utc = $CreatedUtc
        source = [ordered]@{ url = $SourceUrl; assets = $assets }
        encryption = [ordered]@{
            scheme = 'openssl-enc aes-256-cbc pbkdf2 hmac-sha256'
            iterations = $Iterations
            key_id = (Get-KeyId $Passphrase)
            openssl = "openssl enc -d -aes-256-cbc -pbkdf2 -iter $Iterations -md sha256 -pass file:KEYFILE -in NAME.enc -out NAME"
        }
        files = $files
    }
    $mPath = Join-Path $SetDir 'MANIFEST.json'
    Write-Utf8File $mPath (($manifest | ConvertTo-Json -Depth 6) + "`n")
    Protect-BackupFile -InFile $mPath -OutFile "$mPath.enc" -Passphrase $Passphrase -Iterations $Iterations
    Write-Sha256Sums $SetDir
    return $manifest
}

function Write-Sha256Sums([string]$SetDir) {
    $lines = foreach ($f in $script:SetFiles) { "{0}  {1}" -f (Get-Sha256Hex (Join-Path $SetDir $f)), $f }
    Write-Utf8File (Join-Path $SetDir 'SHA256SUMS') (($lines -join "`n") + "`n")
}

function Read-Sha256Sums([string]$Path) {
    $map = [ordered]@{}
    foreach ($line in [System.IO.File]::ReadAllLines($Path)) {
        if (-not $line.Trim()) { continue }
        if ($line -notmatch '^([0-9a-fA-F]{64}) [ *](.+)$') { throw "SHA256SUMS has a malformed line" }
        $map[$Matches[2]] = $Matches[1].ToLowerInvariant()
    }
    return $map
}

function Test-BackupCopy {
    <# Verify one backup set. Returns @{ ok; problems[]; level; date }.
       Without -Passphrase (keyless, used on the second copy): SHA256SUMS lists exactly the four set
       files, every file exists with that hash, nothing else is in the folder, MANIFEST.json says
       the folder's own date and agrees with SHA256SUMS.
       With -Passphrase (full): also the key id matches, MANIFEST.json.enc decrypts to the exact
       bytes of MANIFEST.json (so a re-forged manifest plus checksums is caught), and each asset
       decrypts to the plaintext hash the manifest and the published sidecar both state. #>
    param([Parameter(Mandatory)][string]$SetDir, [string]$Passphrase, [string]$ExpectDate)
    $problems = New-Object System.Collections.Generic.List[string]
    $name = Split-Path -Leaf $SetDir
    if (-not $ExpectDate) { $ExpectDate = $name }
    $level = 'keyless'; if ($Passphrase) { $level = 'full' }
    $result = { param($p) @{ ok = ($p.Count -eq 0); problems = @($p); level = $level; date = $ExpectDate } }
    if (-not (Test-Path -LiteralPath $SetDir -PathType Container)) { $problems.Add("set folder missing"); return (& $result $problems) }
    $sumsPath = Join-Path $SetDir 'SHA256SUMS'
    if (-not (Test-Path -LiteralPath $sumsPath)) { $problems.Add("SHA256SUMS missing"); return (& $result $problems) }
    try { $sums = Read-Sha256Sums $sumsPath } catch { $problems.Add($_.Exception.Message); return (& $result $problems) }
    $listed = @($sums.Keys)
    foreach ($f in $script:SetFiles) { if ($listed -notcontains $f) { $problems.Add("SHA256SUMS does not list $f") } }
    foreach ($f in $listed) { if ($script:SetFiles -notcontains $f) { $problems.Add("SHA256SUMS lists unexpected $f") } }
    $present = @(Get-ChildItem -LiteralPath $SetDir -Force | ForEach-Object Name)
    foreach ($f in $present) { if ($f -ne 'SHA256SUMS' -and $script:SetFiles -notcontains $f) { $problems.Add("unexpected file in set: $f") } }
    foreach ($f in $script:SetFiles) {
        $p = Join-Path $SetDir $f
        if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { $problems.Add("missing file: $f"); continue }
        if ($sums.Contains($f)) {
            $h = Get-Sha256Hex $p
            if ($h -ne $sums[$f]) { $problems.Add("checksum mismatch: $f") }
        }
    }
    $manifest = $null
    $mPath = Join-Path $SetDir 'MANIFEST.json'
    if (Test-Path -LiteralPath $mPath) {
        try { $manifest = [System.IO.File]::ReadAllText($mPath) | ConvertFrom-Json } catch { $problems.Add("MANIFEST.json does not parse") }
    }
    if ($manifest) {
        if ($manifest.format -ne $script:Format) { $problems.Add("MANIFEST.json format is '$($manifest.format)'") }
        if ($manifest.date -ne $ExpectDate) { $problems.Add("MANIFEST.json is dated $($manifest.date), folder is $ExpectDate") }
        foreach ($mf in @($manifest.files)) {
            if ($sums.Contains($mf.name) -and $sums[$mf.name] -ne $mf.sha256) { $problems.Add("MANIFEST.json and SHA256SUMS disagree on $($mf.name)") }
        }
    }
    if ($Passphrase -and $manifest -and $problems.Count -eq 0) {
        if ($manifest.encryption.key_id -ne (Get-KeyId $Passphrase)) {
            $problems.Add("WRONG KEY (or an altered MANIFEST.json): this set records key id $($manifest.encryption.key_id) and the key given has a different id")
            return (& $result $problems)
        }
        $iter = [int]$manifest.encryption.iterations
        try {
            $inner = Unprotect-BackupBytes (Join-Path $SetDir 'MANIFEST.json.enc') $Passphrase $iter
            $outer = [System.IO.File]::ReadAllBytes($mPath)
            if ((Get-BytesSha256Hex $inner) -ne (Get-BytesSha256Hex $outer)) { $problems.Add("MANIFEST.json does not match its encrypted copy (altered after it was written)") }
        } catch { $problems.Add($_.Exception.Message) }
        foreach ($mf in @($manifest.files)) {
            $asset = @($manifest.source.assets | Where-Object { $_.name -eq $mf.plaintext })[0]
            try {
                $h = Unprotect-BackupFile -InFile (Join-Path $SetDir $mf.name) -Passphrase $Passphrase -Iterations $iter
                if ($h -ne $asset.sha256 -or $h -ne $asset.published_sha256) { $problems.Add("decrypted $($mf.plaintext) hash $h does not match the manifest") }
            } catch { $problems.Add($_.Exception.Message) }
        }
    }
    return (& $result $problems)
}

function Restore-BackupSet {
    <# Decrypt a set into OutDir after a full verification. Writes raw.tar.gz and state.tar.gz plus
       their .sha256 sidecars, so the output is byte-for-byte what the release published that day
       and pipeline/restore_drill.py can take it directly. #>
    param([Parameter(Mandatory)][string]$SetDir, [Parameter(Mandatory)][string]$OutDir,
          [Parameter(Mandatory)][string]$Passphrase)
    $check = Test-BackupCopy -SetDir $SetDir -Passphrase $Passphrase
    if (-not $check.ok) { throw ("refusing to restore, the set failed verification:`n  " + ($check.problems -join "`n  ")) }
    $manifest = [System.IO.File]::ReadAllText((Join-Path $SetDir 'MANIFEST.json')) | ConvertFrom-Json
    New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
    $out = @()
    foreach ($mf in @($manifest.files)) {
        $asset = @($manifest.source.assets | Where-Object { $_.name -eq $mf.plaintext })[0]
        $dst = Join-Path $OutDir $mf.plaintext
        $h = Unprotect-BackupFile -InFile (Join-Path $SetDir $mf.name) -OutFile $dst -Passphrase $Passphrase -Iterations ([int]$manifest.encryption.iterations)
        if ($h -ne $asset.published_sha256) { throw "restored $($mf.plaintext) hash $h does not match the published $($asset.published_sha256)" }
        Write-Utf8File "$dst.sha256" ("{0}  {1}`n" -f $h, $mf.plaintext)
        $out += [pscustomobject]@{ file = $mf.plaintext; bytes = (Get-Item -LiteralPath $dst).Length; sha256 = $h }
    }
    return $out
}

# ----------------------------------------------------------------------------------------------
# Retention: 14 daily + 12 monthly
# ----------------------------------------------------------------------------------------------
function Get-RetentionPlan {
    <# Dates: the names of the GOOD dated sets at one location. Returns @{ keep; prune; reasons }.
       daily   = the KeepDaily most recent sets by count, not by calendar, so a week with no runs
                 never shrinks history;
       monthly = the newest set of each of the KeepMonthly most recent months that have a set
                 (month-end copies once a month is over; the current month's newest meanwhile).
       Keep = the union. Anything not a valid yyyy-MM-dd name is never returned in either list,
       so this function can only ever propose deleting a well-named dated set. #>
    param([string[]]$Dates, [int]$KeepDaily = 14, [int]$KeepMonthly = 12)
    $valid = @($Dates | Where-Object { $_ -and (Test-IsoDate $_) } | Sort-Object -Unique -Descending)
    $reasons = [ordered]@{}
    $i = 0
    foreach ($d in $valid) { if ($i -lt $KeepDaily) { $reasons[$d] = 'daily' }; $i++ }
    $months = New-Object System.Collections.Generic.List[string]
    foreach ($d in $valid) {
        $m = $d.Substring(0, 7)
        if ($months.Contains($m)) { continue }
        if ($months.Count -ge $KeepMonthly) { break }
        $months.Add($m)
        if ($reasons.Contains($d)) { $reasons[$d] = $reasons[$d] + '+monthly' } else { $reasons[$d] = 'monthly' }
    }
    $keep = @($valid | Where-Object { $reasons.Contains($_) })
    $prune = @($valid | Where-Object { -not $reasons.Contains($_) })
    return @{ keep = $keep; prune = $prune; reasons = $reasons }
}

# ----------------------------------------------------------------------------------------------
# Locations. A location is the root folder holding dated sets. 'local' is a path on this machine
# (also a UNC path or mapped drive). 'ssh' is a folder on another Windows machine reached over the
# existing outbound, key-based SSH: nothing on either machine listens for anything new.
# ----------------------------------------------------------------------------------------------
$script:SshExe = 'ssh.exe'
$script:ScpExe = 'scp.exe'
function Set-BackupTransportTools([string]$Ssh, [string]$Scp) { $script:SshExe = $Ssh; $script:ScpExe = $Scp }

function Join-RemotePath([string]$a, [string]$b) { $a.TrimEnd('\', '/') + '\' + $b.TrimStart('\', '/') }

function Test-SshReachable([string]$SshHost) {
    # Does SSH answer without asking for a password? Judged by the answer alone: a machine whose own
    # profile script is blocked prints a warning first, and under 'Stop' Windows PowerShell 5.1 turns
    # any warning from ssh into an error, which stopped the install on 2026-12-27.
    $ErrorActionPreference = 'Continue'
    $answer = & $script:SshExe -o BatchMode=yes -o ConnectTimeout=15 $SshHost 'echo onscript-ssh-ok' 2>&1
    return [bool](@($answer | Where-Object { "$_".Trim() -eq 'onscript-ssh-ok' }).Count)
}

function Invoke-RemotePowerShell([string]$SshHost, [string]$Script) {
    $enc = [Convert]::ToBase64String([System.Text.Encoding]::Unicode.GetBytes("`$ProgressPreference='SilentlyContinue'; `$ErrorActionPreference='Stop'; " + $Script))
    $ErrorActionPreference = 'Continue'   # judged by the exit code; see Test-SshReachable
    $out = & $script:SshExe -o BatchMode=yes -o ConnectTimeout=20 $SshHost "powershell -NoProfile -NonInteractive -EncodedCommand $enc" 2>&1
    $code = $LASTEXITCODE
    $text = @($out | ForEach-Object { "$_" } | Where-Object { $_ -notmatch 'Microsoft.PowerShell_profile|running scripts is disabled|about_Execution_Policies|^At line:|^\+ |CategoryInfo|FullyQualifiedErrorId|^\s*$|^\. :' })
    if ($code -ne 0) { throw "remote command failed on the second-copy host (exit $code): $($text -join ' | ')" }
    return $text
}

function Invoke-Scp([string]$From, [string]$To) {
    # Callers judge $LASTEXITCODE. A warning on the way is not a failure; see Test-SshReachable.
    $ErrorActionPreference = 'Continue'
    & $script:ScpExe -q -B -o ConnectTimeout=20 $From $To 2>&1 | Out-Null
}

function Get-LocationSets($Loc) {
    if ($Loc.kind -eq 'local') {
        if (-not (Test-Path -LiteralPath $Loc.path)) { return @() }
        return @(Get-ChildItem -LiteralPath $Loc.path -Directory | Where-Object { Test-IsoDate $_.Name } | ForEach-Object Name)
    }
    $p = $Loc.path.Replace("'", "''")
    $lines = Invoke-RemotePowerShell $Loc.host "if (Test-Path -LiteralPath '$p') { Get-ChildItem -LiteralPath '$p' -Directory | ForEach-Object Name }"
    return @($lines | Where-Object { Test-IsoDate $_ })
}

function Get-RemoteHashes($Loc, [string]$Rel) {
    $p = (Join-RemotePath $Loc.path $Rel).Replace("'", "''")
    $lines = Invoke-RemotePowerShell $Loc.host "Get-ChildItem -LiteralPath '$p' -File -Force | ForEach-Object { `$_.Name + '|' + (Get-FileHash -LiteralPath `$_.FullName -Algorithm SHA256).Hash.ToLowerInvariant() }"
    $map = @{}
    foreach ($l in $lines) { $i = $l.LastIndexOf('|'); if ($i -gt 0) { $map[$l.Substring(0, $i)] = $l.Substring($i + 1) } }
    return $map
}

function Test-LocationSet($Loc, [string]$Date, [string]$Passphrase) {
    # Local: full check when a key is given. Remote: keyless, hashes computed on the remote disk
    # itself (not on the bytes we sent), compared with the SHA256SUMS we hold.
    if ($Loc.kind -eq 'local') { return (Test-BackupCopy -SetDir (Join-Path $Loc.path $Date) -Passphrase $Passphrase) }
    $problems = New-Object System.Collections.Generic.List[string]
    try {
        $remote = Get-RemoteHashes $Loc $Date
        $expected = @{}
        foreach ($f in $script:SetFiles) { $expected[$f] = $null }
        $expected['SHA256SUMS'] = $null
        foreach ($k in $remote.Keys) { if (-not $expected.ContainsKey($k)) { $problems.Add("unexpected file in remote set: $k") } }
        $tmp = Join-Path ([IO.Path]::GetTempPath()) ("onscript-sums-" + [guid]::NewGuid().ToString('N'))
        try {
            Copy-FromLocation $Loc "$Date/SHA256SUMS" $tmp
            $sums = Read-Sha256Sums $tmp
            if ($remote['SHA256SUMS'] -ne (Get-Sha256Hex $tmp)) { $problems.Add("remote SHA256SUMS changed in transit") }
        } finally { Remove-Item -LiteralPath $tmp -ErrorAction SilentlyContinue }
        foreach ($f in $script:SetFiles) {
            if (-not $remote.ContainsKey($f)) { $problems.Add("missing file in remote set: $f") }
            elseif ($remote[$f] -ne $sums[$f]) { $problems.Add("checksum mismatch in remote set: $f") }
        }
    } catch { $problems.Add($_.Exception.Message) }
    return @{ ok = ($problems.Count -eq 0); problems = @($problems); level = 'keyless-remote'; date = $Date }
}

function Copy-FromLocation($Loc, [string]$Rel, [string]$LocalDest) {
    if ($Loc.kind -eq 'local') { Copy-Item -LiteralPath (Join-Path $Loc.path $Rel) -Destination $LocalDest -ErrorAction Stop; return }
    $remotePath = (Join-RemotePath $Loc.path $Rel) -replace '\\', '/'
    Invoke-Scp "$($Loc.host):$remotePath" $LocalDest
    if ($LASTEXITCODE -ne 0) { throw "could not read $Rel from the second-copy host (scp exit $LASTEXITCODE)" }
}

function Send-SetToLocation($Loc, [string]$LocalSetDir, [string]$Date) {
    <# Copy a verified set into <root>\.incoming\<date>, verify it THERE, then rename it into place.
       A copy that fails half way is never visible as a dated set, so it is never counted or kept. #>
    $incomingRel = ".incoming\$Date"
    if ($Loc.kind -eq 'local') {
        $inc = Join-Path $Loc.path $incomingRel
        if (Test-Path -LiteralPath $inc) { Remove-Item -LiteralPath $inc -Recurse -Force }
        New-Item -ItemType Directory -Force -Path $inc | Out-Null
        Get-ChildItem -LiteralPath $LocalSetDir -File | Copy-Item -Destination $inc
        $check = Test-BackupCopy -SetDir $inc -ExpectDate $Date
        if (-not $check.ok) { throw ("second copy failed verification after write: " + ($check.problems -join '; ')) }
        Move-Item -LiteralPath $inc -Destination (Join-Path $Loc.path $Date)
        return
    }
    $root = $Loc.path.Replace("'", "''")
    Invoke-RemotePowerShell $Loc.host "`$i = Join-Path '$root' '$incomingRel'; if (Test-Path -LiteralPath `$i) { Remove-Item -LiteralPath `$i -Recurse -Force }; New-Item -ItemType Directory -Force -Path `$i | Out-Null" | Out-Null
    $dest = (Join-RemotePath $Loc.path $incomingRel) -replace '\\', '/'
    foreach ($f in @(Get-ChildItem -LiteralPath $LocalSetDir -File)) {
        Invoke-Scp $f.FullName "$($Loc.host):$dest/$($f.Name)"
        if ($LASTEXITCODE -ne 0) { throw "scp of $($f.Name) to the second-copy host failed (exit $LASTEXITCODE)" }
    }
    $incLoc = @{ kind = 'ssh'; host = $Loc.host; path = (Join-RemotePath $Loc.path '.incoming') }
    $check = Test-LocationSet $incLoc $Date $null
    if (-not $check.ok) { throw ("second copy failed verification after write: " + ($check.problems -join '; ')) }
    Invoke-RemotePowerShell $Loc.host "Move-Item -LiteralPath (Join-Path '$root' '$incomingRel') -Destination (Join-Path '$root' '$Date')" | Out-Null
}

function Send-ToolsToLocation($Loc, [string]$ToolsDir) {
    # The restore tools travel with every copy so a set restores with nothing else installed.
    if ($Loc.kind -eq 'local') {
        $dst = Join-Path $Loc.path '_restore-tools'
        New-Item -ItemType Directory -Force -Path $dst | Out-Null
        Get-ChildItem -LiteralPath $ToolsDir -File | Copy-Item -Destination $dst -Force
        return
    }
    $root = $Loc.path.Replace("'", "''")
    Invoke-RemotePowerShell $Loc.host "New-Item -ItemType Directory -Force -Path (Join-Path '$root' '_restore-tools') | Out-Null" | Out-Null
    $dest = (Join-RemotePath $Loc.path '_restore-tools') -replace '\\', '/'
    foreach ($f in @(Get-ChildItem -LiteralPath $ToolsDir -File)) {
        Invoke-Scp $f.FullName "$($Loc.host):$dest/$($f.Name)"
        if ($LASTEXITCODE -ne 0) { throw "scp of restore tool $($f.Name) failed (exit $LASTEXITCODE)" }
    }
}

function Remove-LocationSet($Loc, [string]$Date) {
    if (-not (Test-IsoDate $Date)) { throw "refusing to delete a non-date name '$Date'" }
    if ($Loc.kind -eq 'local') { Remove-Item -LiteralPath (Join-Path $Loc.path $Date) -Recurse -Force; return }
    $root = $Loc.path.Replace("'", "''")
    Invoke-RemotePowerShell $Loc.host "Remove-Item -LiteralPath (Join-Path '$root' '$Date') -Recurse -Force" | Out-Null
}

function Invoke-LocationPrune($Loc, [string]$Today, [int]$KeepDaily, [int]$KeepMonthly, [int]$MaxDeletes) {
    <# Called only after this location holds a verified set for $Today.
       Two guards from the independent review (2026-12-22):
       - a set dated after $Today (clock jumped, or a stray folder) would take a daily and a monthly
         slot and evict good copies, so its presence refuses the prune at EVERY location;
       - a damaged older set must not count toward 14 + 12 in place of a good one, so every set the
         plan would keep is checked (keyless: checksums on that location's own disk) and a set that
         fails is left in place, reported, and not counted; the plan is then recomputed. #>
    $sets = @(Get-LocationSets $Loc)
    if ($sets -notcontains $Today) { throw "prune refused: no set for $Today at this location" }
    $future = @($sets | Where-Object { $_ -gt $Today })
    if ($future.Count) { throw "prune refused: set(s) dated after $Today exist ($($future -join ', ')); check the clock" }
    $damaged = @()
    while ($true) {
        $plan = Get-RetentionPlan -Dates @($sets | Where-Object { $damaged -notcontains $_ }) -KeepDaily $KeepDaily -KeepMonthly $KeepMonthly
        $newlyBad = @()
        foreach ($d in $plan.keep) {
            if ($d -eq $Today -or $script:CheckedOk -contains "$($Loc.path)|$d") { continue }
            $chk = Test-LocationSet $Loc $d $null
            if ($chk.ok) { $script:CheckedOk += "$($Loc.path)|$d" } else { $newlyBad += $d }
        }
        if (-not $newlyBad.Count) { break }
        $damaged += $newlyBad
    }
    if ($plan.keep -notcontains $Today) { throw "prune refused: retention would not keep today's set" }
    $deleted = @(); $deferred = @()
    foreach ($d in @($plan.prune | Sort-Object)) {
        if ($damaged -contains $d) { continue }
        if ($deleted.Count -ge $MaxDeletes) { $deferred += $d; continue }
        Remove-LocationSet $Loc $d
        $deleted += $d
    }
    return @{ kept = @($plan.keep); deleted = $deleted; deferred = $deferred; damaged = $damaged }
}

Export-ModuleMember -Function Get-Sha256Hex, Read-Passphrase, Get-KeyId, New-RandomPassphrase,
    Protect-BackupFile, Unprotect-BackupFile, New-BackupSet, Test-BackupCopy, Restore-BackupSet,
    Get-RetentionPlan, Test-IsoDate, Read-Sha256Sums, Write-Sha256Sums, Set-BackupTransportTools, Test-SshReachable,
    Invoke-RemotePowerShell, Get-LocationSets, Get-RemoteHashes, Test-LocationSet, Copy-FromLocation, Send-SetToLocation,
    Send-ToolsToLocation, Remove-LocationSet, Invoke-LocationPrune, Write-Utf8File, Read-PublishedSha256
